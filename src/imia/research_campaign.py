"""Evidence-governed orchestration for bounded IMIA research campaigns.

W3.16 composes the existing W3.10-W3.15 modules. Questions, hypotheses,
candidate designs, forecasts and policy benchmark observations are explicit
caller inputs. Only the W3.12 bounded computational experiment is executable.
No result is promoted to scientific truth and no policy is activated.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, replace
from typing import Any, Iterable

from imia.adaptive_policy_gate import PolicyBenchmarkObservation, evaluate_policy_change
from imia.adaptive_research import ResearchPlan, ResearchTask, select_next_task
from imia.experiment_design import ExperimentDesignCandidate, rank_experiment_designs
from imia.experiment_evaluation import ExperimentOutcomeForecast, evaluate_experiment_result
from imia.experiment_research_integration import (
    ComputationalExperimentSpec,
    execute_computational_experiment,
)

SCHEMA = "imia.research-campaign.v1"


@dataclass(frozen=True)
class ResearchQuestion:
    question_id: str
    text: str


@dataclass(frozen=True)
class ResearchHypothesis:
    hypothesis_id: str
    question_id: str
    statement: str
    assumptions: tuple[str, ...] = ()


@dataclass(frozen=True)
class CampaignEvent:
    sequence: int
    event_type: str
    entity_id: str
    details: dict[str, Any]


@dataclass(frozen=True)
class ResearchCampaign:
    campaign_id: str
    plan: ResearchPlan
    questions: tuple[ResearchQuestion, ...] = ()
    hypotheses: tuple[ResearchHypothesis, ...] = ()
    candidates: tuple[ExperimentDesignCandidate, ...] = ()
    enqueued_candidate_ids: tuple[str, ...] = ()
    results: tuple[dict[str, Any], ...] = ()
    evaluations: tuple[dict[str, Any], ...] = ()
    policy_reviews: tuple[dict[str, Any], ...] = ()
    events: tuple[CampaignEvent, ...] = ()
    schema: str = SCHEMA

    def validate(self) -> list[str]:
        errors: list[str] = []
        if self.schema != SCHEMA:
            errors.append("unsupported campaign schema")
        if not isinstance(self.campaign_id, str) or not self.campaign_id.strip():
            errors.append("campaign_id must be non-empty")
        errors.extend(self.plan.validate())
        question_ids = [item.question_id for item in self.questions]
        hypothesis_ids = [item.hypothesis_id for item in self.hypotheses]
        candidate_ids = [item.candidate_id for item in self.candidates]
        if len(question_ids) != len(set(question_ids)):
            errors.append("question IDs must be unique")
        if len(hypothesis_ids) != len(set(hypothesis_ids)):
            errors.append("hypothesis IDs must be unique")
        if len(candidate_ids) != len(set(candidate_ids)):
            errors.append("candidate IDs must be unique")
        known_questions = set(question_ids)
        for item in self.hypotheses:
            if item.question_id not in known_questions:
                errors.append(f"{item.hypothesis_id}: unknown question")
        known_hypotheses = set(hypothesis_ids)
        for item in self.candidates:
            errors.extend(f"{item.candidate_id}: {e}" for e in item.validate())
            if item.hypothesis_id not in known_hypotheses:
                errors.append(f"{item.candidate_id}: unknown hypothesis")
        if len(self.enqueued_candidate_ids) != len(set(self.enqueued_candidate_ids)):
            errors.append("enqueued candidate IDs must be unique")
        if not set(self.enqueued_candidate_ids).issubset(set(candidate_ids)):
            errors.append("enqueued candidate IDs must refer to registered candidates")
        task_ids = {task.task_id for task in self.plan.tasks}
        candidate_task_ids = {
            item.spec.task_id for item in self.candidates
            if item.candidate_id in set(self.enqueued_candidate_ids)
        }
        if not candidate_task_ids.issubset(task_ids):
            errors.append("every enqueued candidate must have a research task")
        if any(item.get("task_id") not in task_ids for item in self.results):
            errors.append("result references an unknown task")
        if any(item.get("task_id") not in task_ids for item in self.evaluations):
            errors.append("evaluation references an unknown task")
        if [event.sequence for event in self.events] != list(range(1, len(self.events) + 1)):
            errors.append("campaign event sequence must be contiguous and ordered")
        return errors

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema": self.schema,
            "campaign_id": self.campaign_id,
            "plan": self.plan.to_dict(),
            "questions": [asdict(item) for item in self.questions],
            "hypotheses": [asdict(item) for item in self.hypotheses],
            "candidates": [{
                "candidate_id": item.candidate_id,
                "hypothesis_id": item.hypothesis_id,
                "task_id": item.spec.task_id,
                "assumptions": list(item.assumptions),
                "variables": list(item.variables),
                "expected_outcomes": list(item.expected_outcomes),
                "measured_outputs": list(item.measured_outputs),
                "declared_assessments": {
                    "expected_information_gain": item.expected_information_gain,
                    "hypothesis_relevance": item.hypothesis_relevance,
                    "execution_feasibility": item.execution_feasibility,
                    "risk": item.risk,
                },
            } for item in self.candidates],
            "enqueued_candidate_ids": list(self.enqueued_candidate_ids),
            "results": list(self.results),
            "evaluations": list(self.evaluations),
            "policy_reviews": list(self.policy_reviews),
            "events": [asdict(item) for item in self.events],
            "policy_activation_performed": False,
            "knowledge_promoted": False,
            "scientific_truth_established": False,
        }


def _event(campaign: ResearchCampaign, kind: str, entity_id: str,
           details: dict[str, Any] | None = None) -> ResearchCampaign:
    event = CampaignEvent(len(campaign.events) + 1, kind, entity_id, details or {})
    return replace(campaign, events=campaign.events + (event,))


def _checked(campaign: ResearchCampaign) -> ResearchCampaign:
    errors = campaign.validate()
    if errors:
        raise ValueError("; ".join(errors))
    return campaign


def create_campaign(campaign_id: str, *, budget: float = 100.0) -> ResearchCampaign:
    campaign = ResearchCampaign(campaign_id=campaign_id, plan=ResearchPlan(budget=budget))
    return _checked(campaign)


def register_question(campaign: ResearchCampaign, question: ResearchQuestion) -> ResearchCampaign:
    _checked(campaign)
    if not question.question_id.strip() or not question.text.strip():
        raise ValueError("question ID and text must be non-empty")
    if any(item.question_id == question.question_id for item in campaign.questions):
        raise ValueError("duplicate question ID")
    revised = replace(campaign, questions=campaign.questions + (question,))
    return _checked(_event(revised, "QUESTION_REGISTERED", question.question_id))


def register_hypothesis(campaign: ResearchCampaign,
                        hypothesis: ResearchHypothesis) -> ResearchCampaign:
    _checked(campaign)
    if not hypothesis.hypothesis_id.strip() or not hypothesis.statement.strip():
        raise ValueError("hypothesis ID and statement must be non-empty")
    if not any(q.question_id == hypothesis.question_id for q in campaign.questions):
        raise ValueError("hypothesis must reference a registered question")
    if any(h.hypothesis_id == hypothesis.hypothesis_id for h in campaign.hypotheses):
        raise ValueError("duplicate hypothesis ID")
    revised = replace(campaign, hypotheses=campaign.hypotheses + (hypothesis,))
    return _checked(_event(revised, "HYPOTHESIS_REGISTERED", hypothesis.hypothesis_id))


def register_candidate(campaign: ResearchCampaign,
                       candidate: ExperimentDesignCandidate) -> ResearchCampaign:
    _checked(campaign)
    errors = candidate.validate()
    if errors:
        raise ValueError("; ".join(errors))
    if not any(h.hypothesis_id == candidate.hypothesis_id for h in campaign.hypotheses):
        raise ValueError("candidate must reference a registered hypothesis")
    if any(c.candidate_id == candidate.candidate_id for c in campaign.candidates):
        raise ValueError("duplicate candidate ID")
    if any(c.spec.task_id == candidate.spec.task_id for c in campaign.candidates):
        raise ValueError("duplicate candidate task ID")
    revised = replace(campaign, candidates=campaign.candidates + (candidate,))
    return _checked(_event(revised, "EXPERIMENT_CANDIDATE_REGISTERED",
                           candidate.candidate_id, {"hypothesis_id": candidate.hypothesis_id}))


def rank_and_enqueue(campaign: ResearchCampaign, *, minimum_score: float = 0.0
                     ) -> tuple[ResearchCampaign, dict[str, Any]]:
    """Rank registered, not-yet-enqueued designs and enqueue the top eligible one."""
    _checked(campaign)
    pending = tuple(c for c in campaign.candidates
                    if c.candidate_id not in campaign.enqueued_candidate_ids)
    remaining = campaign.plan.budget - campaign.plan.spent - campaign.plan.reserved
    ranking = rank_experiment_designs(pending, budget=remaining,
                                      minimum_score=minimum_score)
    selected_id = ranking["selected_candidate_id"]
    if selected_id is None:
        return campaign, ranking
    selected = next(c for c in pending if c.candidate_id == selected_id)
    task = ResearchTask(
        task_id=selected.spec.task_id,
        question=selected.spec.question,
        task_type="COMPUTATIONAL_EXPERIMENT",
        priority=0,
        estimated_cost=selected.spec.estimated_cost,
        evidence_state="HYPOTHESIZED",
    )
    from imia.adaptive_research import add_research_task
    revised_plan = add_research_task(campaign.plan, task)
    revised = replace(campaign, plan=revised_plan,
                      enqueued_candidate_ids=campaign.enqueued_candidate_ids + (selected_id,))
    revised = _event(revised, "EXPERIMENT_SELECTED_AND_QUEUED", selected_id,
                     {"task_id": selected.spec.task_id, "ranking_method": ranking["ranking_method"],
                      "score": next(x["score"] for x in ranking["ranked_candidates"]
                                     if x["candidate_id"] == selected_id)})
    return _checked(revised), ranking


def _plan_from_dict(value: dict[str, Any]) -> ResearchPlan:
    tasks = tuple(ResearchTask(**item) for item in value["tasks"])
    return ResearchPlan(tasks=tasks, budget=value["budget"], spent=value["spent"],
                        reserved=value["reserved"], next_sequence=value["next_sequence"],
                        schema=value["schema"])


def execute_next(campaign: ResearchCampaign, *, actual_cost: float | None = None
                 ) -> tuple[ResearchCampaign, dict[str, Any]]:
    """Select and execute one queued W3.12 bounded computational experiment."""
    _checked(campaign)
    decision = select_next_task(campaign.plan)
    if decision["decision"] != "SELECTED":
        return campaign, decision
    selected_id = decision["selected"]["task_id"]
    candidate = next((c for c in campaign.candidates if c.spec.task_id == selected_id), None)
    if candidate is None:
        raise ValueError("selected task has no registered experiment candidate")
    running_plan = _plan_from_dict(decision["plan"])
    result = execute_computational_experiment(
        running_plan, candidate.spec, actual_cost=actual_cost
    )
    revised_plan = _plan_from_dict(result["task_plan"])
    revised = replace(campaign, plan=revised_plan, results=campaign.results + (result,))
    revised = _event(revised, "EXPERIMENT_EXECUTED", selected_id,
                     {"outcome": result["outcome"],
                      "result_digest": result.get("result_digest")})
    return _checked(revised), result


def evaluate_result(campaign: ResearchCampaign, task_id: str, *,
                    forecast: ExperimentOutcomeForecast | None = None,
                    prior_uncertainty: dict[str, float] | None = None,
                    posterior_uncertainty: dict[str, float] | None = None
                    ) -> tuple[ResearchCampaign, dict[str, Any]]:
    _checked(campaign)
    if any(item["task_id"] == task_id for item in campaign.evaluations):
        raise ValueError("task already has a campaign evaluation")
    result = next((item for item in reversed(campaign.results)
                   if item["task_id"] == task_id), None)
    if result is None:
        raise KeyError(f"no retained result for task: {task_id}")
    evaluation = evaluate_experiment_result(
        result, forecast=forecast, prior_uncertainty=prior_uncertainty,
        posterior_uncertainty=posterior_uncertainty,
    )
    revised = replace(campaign, evaluations=campaign.evaluations + (evaluation,))
    revised = _event(revised, "EXPERIMENT_RESULT_EVALUATED", task_id,
                     {"evaluation_status": evaluation["evaluation_status"],
                      "brier_score": evaluation["brier_score"]})
    return _checked(revised), evaluation


def review_policy_change(campaign: ResearchCampaign,
                         observations: Iterable[PolicyBenchmarkObservation], *,
                         baseline_policy_id: str, candidate_policy_id: str,
                         minimum_train_cases: int = 10,
                         minimum_holdout_cases: int = 20,
                         minimum_improvement: float = 0.01
                         ) -> tuple[ResearchCampaign, dict[str, Any]]:
    """Submit caller-provided paired benchmark evidence to the W3.15 review gate."""
    _checked(campaign)
    review = evaluate_policy_change(
        observations, baseline_policy_id=baseline_policy_id,
        candidate_policy_id=candidate_policy_id,
        minimum_train_cases=minimum_train_cases,
        minimum_holdout_cases=minimum_holdout_cases,
        minimum_improvement=minimum_improvement,
    )
    revised = replace(campaign, policy_reviews=campaign.policy_reviews + (review,))
    revised = _event(revised, "POLICY_CHANGE_REVIEW_GATE_EVALUATED",
                     candidate_policy_id, {"gate_status": review["gate_status"],
                                           "blocking_reasons": review["blocking_reasons"]})
    return _checked(revised), review


def reprioritize_with_explicit_assessments(
    campaign: ResearchCampaign,
    assessments: dict[str, dict[str, float]],
) -> ResearchCampaign:
    """Replace candidate heuristic inputs only when a caller supplies new assessments.

    This preserves evidence-driven human/agent feedback as explicit input; it
    does not infer new probabilities or update weights from one observed result.
    """
    _checked(campaign)
    unknown = set(assessments) - {c.candidate_id for c in campaign.candidates}
    if unknown:
        raise ValueError("assessments reference unknown candidates")
    revised_candidates = []
    for candidate in campaign.candidates:
        values = assessments.get(candidate.candidate_id)
        if values is None:
            revised_candidates.append(candidate)
            continue
        revised_candidates.append(replace(
            candidate,
            expected_information_gain=values["expected_information_gain"],
            hypothesis_relevance=values["hypothesis_relevance"],
            execution_feasibility=values["execution_feasibility"],
            risk=values["risk"],
        ))
    revised = replace(campaign, candidates=tuple(revised_candidates))
    revised = _event(revised, "CANDIDATE_ASSESSMENTS_UPDATED",
                     campaign.campaign_id,
                     {"candidate_ids": sorted(assessments),
                      "source": "explicit_caller_assessments"})
    return _checked(revised)
