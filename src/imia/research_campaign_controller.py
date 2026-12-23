"""Evidence-governed orchestration of one bounded research campaign cycle.

The controller composes existing question/task registration, experiment
selection, budget-aware scheduling, deterministic execution/replay, evaluation,
and the W3.15 review gate. It does not invent hypotheses, run arbitrary code,
or activate policies.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable

from imia.adaptive_policy_gate import PolicyBenchmarkObservation, evaluate_policy_change
from imia.adaptive_research import ResearchPlan, ResearchTask, select_next_task
from imia.experiment_design import (
    ExperimentDesignCandidate,
    enqueue_selected_experiment,
    rank_experiment_designs,
)
from imia.experiment_evaluation import (
    ExperimentOutcomeForecast,
    evaluate_experiment_result,
)
from imia.experiment_research_integration import (
    ComputationalExperimentSpec,
    execute_computational_experiment,
)

SCHEMA = "imia.research-campaign-cycle.v1"


def _plan_from_dict(data: dict[str, Any]) -> ResearchPlan:
    """Rehydrate the scheduler snapshot without dropping accounting fields."""
    return ResearchPlan(
        tasks=tuple(ResearchTask(**item) for item in data["tasks"]),
        budget=data["budget"],
        spent=data["spent"],
        reserved=data["reserved"],
        next_sequence=data["next_sequence"],
        schema=data.get("schema", "imia.adaptive-research-plan.v1"),
    )


@dataclass(frozen=True)
class CampaignRequest:
    campaign_id: str
    research_question: str
    plan: ResearchPlan
    candidates: tuple[ExperimentDesignCandidate, ...]
    design_budget: float
    minimum_design_score: float = 0.0
    selected_priority: int = 0
    selected_parent_task_id: str | None = None

    def validate(self) -> list[str]:
        errors: list[str] = []
        if not isinstance(self.campaign_id, str) or not self.campaign_id.strip():
            errors.append("campaign_id must be non-empty")
        if not isinstance(self.research_question, str) or not self.research_question.strip():
            errors.append("research_question must be non-empty")
        errors.extend(f"plan: {item}" for item in self.plan.validate())
        if not isinstance(self.candidates, tuple) or not self.candidates:
            errors.append("candidates must be a non-empty tuple")
        if isinstance(self.selected_priority, bool) or not isinstance(self.selected_priority, int):
            errors.append("selected_priority must be an integer")
        if self.selected_parent_task_id is not None and not any(
            task.task_id == self.selected_parent_task_id for task in self.plan.tasks
        ):
            errors.append("selected_parent_task_id must reference a registered task")
        return errors


def run_campaign_cycle(
    request: CampaignRequest,
    *,
    forecasts: Iterable[ExperimentOutcomeForecast] = (),
    policy_observations: Iterable[PolicyBenchmarkObservation] = (),
    baseline_policy_id: str | None = None,
    candidate_policy_id: str | None = None,
    minimum_train_cases: int = 10,
    minimum_holdout_cases: int = 20,
    minimum_policy_improvement: float = 0.01,
) -> dict[str, Any]:
    """Run one selected bounded experiment and retain its evaluation.

    Existing higher-priority queued work may be selected first. In that case
    this cycle reports DEFERRED and does not execute a different experiment.
    Policy review is optional and requires both policy IDs plus observations.
    """
    errors = request.validate()
    if errors:
        raise ValueError("; ".join(errors))

    ranking = rank_experiment_designs(
        request.candidates,
        budget=request.design_budget,
        minimum_score=request.minimum_design_score,
    )
    if ranking["selected_candidate_id"] is None:
        return {
            "schema": SCHEMA,
            "campaign_id": request.campaign_id,
            "research_question": request.research_question,
            "cycle_status": "NO_ELIGIBLE_EXPERIMENT",
            "ranking": ranking,
            "task_plan": request.plan.to_dict(),
            "execution": None,
            "evaluation": None,
            "policy_review": {"status": "NOT_SUBMITTED"},
            "knowledge_promoted": False,
            "policy_activated": False,
            "scientific_truth_established": False,
        }

    selected_id = ranking["selected_candidate_id"]
    selected_item = next(
        item for item in ranking["ranked_candidates"]
        if item["candidate_id"] == selected_id
    )
    spec = selected_item["spec"]
    queued = enqueue_selected_experiment(
        request.plan,
        ranking,
        priority=request.selected_priority,
        parent_task_id=request.selected_parent_task_id,
    )
    scheduling = select_next_task(queued)
    if scheduling["decision"] != "SELECTED":
        return {
            "schema": SCHEMA,
            "campaign_id": request.campaign_id,
            "research_question": request.research_question,
            "cycle_status": scheduling["decision"],
            "ranking": ranking,
            "task_plan": queued.to_dict(),
            "scheduling": scheduling,
            "execution": None,
            "evaluation": None,
            "policy_review": {"status": "NOT_SUBMITTED"},
            "knowledge_promoted": False,
            "policy_activated": False,
            "scientific_truth_established": False,
        }

    selected_task_id = scheduling["selected"]["task_id"]
    if selected_task_id != spec.task_id:
        return {
            "schema": SCHEMA,
            "campaign_id": request.campaign_id,
            "research_question": request.research_question,
            "cycle_status": "DEFERRED_BY_EXISTING_QUEUE_PRIORITY",
            "ranking": ranking,
            "task_plan": queued.to_dict(),
            "scheduling": scheduling,
            "execution": None,
            "evaluation": None,
            "policy_review": {"status": "NOT_SUBMITTED"},
            "knowledge_promoted": False,
            "policy_activated": False,
            "scientific_truth_established": False,
        }

    forecast_map: dict[str, ExperimentOutcomeForecast] = {}
    for forecast_item in forecasts:
        if forecast_item.candidate_id in forecast_map:
            raise ValueError(f"duplicate forecast for candidate: {forecast_item.candidate_id}")
        forecast_map[forecast_item.candidate_id] = forecast_item
    forecast = forecast_map.get(selected_id)

    running_plan = _plan_from_dict(scheduling["plan"])
    execution = execute_computational_experiment(running_plan, spec)
    evaluation = evaluate_experiment_result(execution, forecast=forecast)

    observations = tuple(policy_observations)
    if observations or baseline_policy_id is not None or candidate_policy_id is not None:
        if not baseline_policy_id or not candidate_policy_id or not observations:
            policy_review: dict[str, Any] = {
                "status": "BLOCKED",
                "reason": "POLICY_IDS_AND_PAIRED_OBSERVATIONS_REQUIRED",
                "policy_activated": False,
            }
        else:
            gate = evaluate_policy_change(
                observations,
                baseline_policy_id=baseline_policy_id,
                candidate_policy_id=candidate_policy_id,
                minimum_train_cases=minimum_train_cases,
                minimum_holdout_cases=minimum_holdout_cases,
                minimum_improvement=minimum_policy_improvement,
            )
            policy_review = {"status": gate["gate_status"], "gate": gate,
                             "policy_activated": False}
    else:
        policy_review = {"status": "NOT_SUBMITTED", "policy_activated": False}

    return {
        "schema": SCHEMA,
        "campaign_id": request.campaign_id,
        "research_question": request.research_question,
        "cycle_status": "EXECUTED_AND_EVALUATED",
        "ranking": ranking,
        "scheduling": scheduling,
        "execution": execution,
        "evaluation": evaluation,
        "policy_review": policy_review,
        "task_plan": execution["task_plan"],
        "knowledge_promoted": False,
        "policy_activated": False,
        "scientific_truth_established": False,
    }
