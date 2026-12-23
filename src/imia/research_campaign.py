"""Evidence-governed orchestration for bounded IMIA research campaigns."""
from __future__ import annotations

from dataclasses import asdict, dataclass, replace
from typing import Any, Iterable

from imia.adaptive_policy_gate import PolicyBenchmarkObservation, evaluate_policy_change
from imia.adaptive_research import ResearchPlan, ResearchTask, select_next_task, add_research_task
from imia.experiment_design import ExperimentDesignCandidate, rank_experiment_designs
from imia.experiment_evaluation import ExperimentOutcomeForecast, evaluate_experiment_result
from imia.experiment_research_integration import ComputationalExperimentSpec, execute_computational_experiment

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
        qids = [q.question_id for q in self.questions]
        hids = [h.hypothesis_id for h in self.hypotheses]
        cids = [c.candidate_id for c in self.candidates]
        if len(qids) != len(set(qids)):
            errors.append("question IDs must be unique")
        if len(hids) != len(set(hids)):
            errors.append("hypothesis IDs must be unique")
        if len(cids) != len(set(cids)):
            errors.append("candidate IDs must be unique")
        for h in self.hypotheses:
            if h.question_id not in set(qids):
                errors.append(f"{h.hypothesis_id}: unknown question")
        for c in self.candidates:
            errors.extend(f"{c.candidate_id}: {e}" for e in c.validate())
            if c.hypothesis_id not in set(hids):
                errors.append(f"{c.candidate_id}: unknown hypothesis")
        if len(self.enqueued_candidate_ids) != len(set(self.enqueued_candidate_ids)):
            errors.append("enqueued candidate IDs must be unique")
        if not set(self.enqueued_candidate_ids).issubset(set(cids)):
            errors.append("enqueued candidate IDs must refer to registered candidates")
        task_ids = {t.task_id for t in self.plan.tasks}
        expected = {c.spec.task_id for c in self.candidates if c.candidate_id in set(self.enqueued_candidate_ids)}
        if not expected.issubset(task_ids):
            errors.append("every enqueued candidate must have a research task")
        if any(x.get("task_id") not in task_ids for x in self.results):
            errors.append("result references an unknown task")
        if any(x.get("task_id") not in task_ids for x in self.evaluations):
            errors.append("evaluation references an unknown task")
        if [e.sequence for e in self.events] != list(range(1, len(self.events) + 1)):
            errors.append("campaign event sequence must be contiguous and ordered")
        return errors

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema": self.schema, "campaign_id": self.campaign_id,
            "plan": self.plan.to_dict(),
            "questions": [asdict(x) for x in self.questions],
            "hypotheses": [asdict(x) for x in self.hypotheses],
            "candidates": [{"candidate_id": c.candidate_id, "hypothesis_id": c.hypothesis_id,
                "task_id": c.spec.task_id,
                "spec": {"task_id": c.spec.task_id, "question": c.spec.question,
                    "problem": c.spec.problem, "max_states": c.spec.max_states,
                    "software_version": c.spec.software_version,
                    "environment": c.spec.environment,
                    "estimated_cost": c.spec.estimated_cost},
                "assumptions": list(c.assumptions),
                "variables": list(c.variables), "expected_outcomes": list(c.expected_outcomes),
                "measured_outputs": list(c.measured_outputs),
                "declared_assessments": {"expected_information_gain": c.expected_information_gain,
                    "hypothesis_relevance": c.hypothesis_relevance,
                    "execution_feasibility": c.execution_feasibility, "risk": c.risk}}
                for c in self.candidates],
            "enqueued_candidate_ids": list(self.enqueued_candidate_ids),
            "results": list(self.results), "evaluations": list(self.evaluations),
            "policy_reviews": list(self.policy_reviews), "events": [asdict(e) for e in self.events],
            "policy_activation_performed": False, "knowledge_promoted": False,
            "scientific_truth_established": False,
        }


def _event(c: ResearchCampaign, kind: str, entity_id: str,
           details: dict[str, Any] | None = None) -> ResearchCampaign:
    return replace(c, events=c.events + (CampaignEvent(len(c.events) + 1, kind, entity_id, details or {}),))


def _checked(c: ResearchCampaign) -> ResearchCampaign:
    errors = c.validate()
    if errors:
        raise ValueError("; ".join(errors))
    return c


def create_campaign(campaign_id: str, *, budget: float = 100.0) -> ResearchCampaign:
    return _checked(ResearchCampaign(campaign_id, ResearchPlan(budget=budget)))


def register_question(c: ResearchCampaign, question: ResearchQuestion) -> ResearchCampaign:
    _checked(c)
    if not question.question_id.strip() or not question.text.strip():
        raise ValueError("question ID and text must be non-empty")
    if any(x.question_id == question.question_id for x in c.questions):
        raise ValueError("duplicate question ID")
    return _checked(_event(replace(c, questions=c.questions + (question,)), "QUESTION_REGISTERED", question.question_id))


def register_hypothesis(c: ResearchCampaign, hypothesis: ResearchHypothesis) -> ResearchCampaign:
    _checked(c)
    if not hypothesis.hypothesis_id.strip() or not hypothesis.statement.strip():
        raise ValueError("hypothesis ID and statement must be non-empty")
    if not any(q.question_id == hypothesis.question_id for q in c.questions):
        raise ValueError("hypothesis must reference a registered question")
    if any(h.hypothesis_id == hypothesis.hypothesis_id for h in c.hypotheses):
        raise ValueError("duplicate hypothesis ID")
    return _checked(_event(replace(c, hypotheses=c.hypotheses + (hypothesis,)), "HYPOTHESIS_REGISTERED", hypothesis.hypothesis_id))


def register_candidate(c: ResearchCampaign, candidate: ExperimentDesignCandidate) -> ResearchCampaign:
    _checked(c)
    errors = candidate.validate()
    if errors:
        raise ValueError("; ".join(errors))
    if not any(h.hypothesis_id == candidate.hypothesis_id for h in c.hypotheses):
        raise ValueError("candidate must reference a registered hypothesis")
    if any(x.candidate_id == candidate.candidate_id for x in c.candidates):
        raise ValueError("duplicate candidate ID")
    if any(x.spec.task_id == candidate.spec.task_id for x in c.candidates):
        raise ValueError("duplicate candidate task ID")
    return _checked(_event(replace(c, candidates=c.candidates + (candidate,)),
                           "EXPERIMENT_CANDIDATE_REGISTERED", candidate.candidate_id,
                           {"hypothesis_id": candidate.hypothesis_id}))


def rank_and_enqueue(c: ResearchCampaign, *, minimum_score: float = 0.0) -> tuple[ResearchCampaign, dict[str, Any]]:
    _checked(c)
    pending = tuple(x for x in c.candidates if x.candidate_id not in c.enqueued_candidate_ids)
    remaining = c.plan.budget - c.plan.spent - c.plan.reserved
    ranking = rank_experiment_designs(pending, budget=remaining, minimum_score=minimum_score)
    selected_id = ranking["selected_candidate_id"]
    if selected_id is None:
        return c, ranking
    selected = next(x for x in pending if x.candidate_id == selected_id)
    task = ResearchTask(task_id=selected.spec.task_id, question=selected.spec.question,
        task_type="COMPUTATIONAL_EXPERIMENT", priority=0,
        estimated_cost=selected.spec.estimated_cost, evidence_state="HYPOTHESIZED")
    plan = add_research_task(c.plan, task)
    revised = replace(c, plan=plan, enqueued_candidate_ids=c.enqueued_candidate_ids + (selected_id,))
    revised = _event(revised, "EXPERIMENT_SELECTED_AND_QUEUED", selected_id,
        {"task_id": selected.spec.task_id, "ranking_method": ranking["ranking_method"],
         "score": next(x["score"] for x in ranking["ranked_candidates"] if x["candidate_id"] == selected_id)})
    return _checked(revised), ranking


def _plan_from_dict(v: dict[str, Any]) -> ResearchPlan:
    return ResearchPlan(tasks=tuple(ResearchTask(**x) for x in v["tasks"]),
        budget=v["budget"], spent=v["spent"], reserved=v["reserved"],
        next_sequence=v["next_sequence"], schema=v["schema"])


def execute_next(c: ResearchCampaign, *, actual_cost: float | None = None) -> tuple[ResearchCampaign, dict[str, Any]]:
    _checked(c)
    decision = select_next_task(c.plan)
    if decision["decision"] != "SELECTED":
        return c, decision
    task_id = decision["selected"]["task_id"]
    if any(result.get("task_id") == task_id for result in c.results):
        return c, {
            "decision": "DUPLICATE_EXECUTION_PREVENTED",
            "task_id": task_id,
            "reason": "a retained campaign result already exists for this task",
            "plan_unchanged": True,
            "execution_started": False,
        }
    target_candidate = next(
        (x for x in c.candidates if x.candidate_id == c.enqueued_candidate_ids[-1]),
        None,
    ) if c.enqueued_candidate_ids else None
    if target_candidate is None:
        raise ValueError("no selected campaign candidate is awaiting execution")
    if task_id != target_candidate.spec.task_id:
        return c, {
            "decision": "DEFERRED_BY_EXISTING_QUEUE_PRIORITY",
            "selected_task_id": task_id,
            "candidate_task_id": target_candidate.spec.task_id,
            "plan_unchanged": True,
        }
    result = execute_computational_experiment(
        _plan_from_dict(decision["plan"]), target_candidate.spec,
        actual_cost=actual_cost,
    )
    revised = replace(c, plan=_plan_from_dict(result["task_plan"]), results=c.results + (result,))
    revised = _event(revised, "EXPERIMENT_EXECUTED", task_id,
        {"outcome": result["outcome"], "result_digest": result.get("result_digest")})
    return _checked(revised), result


def evaluate_result(c: ResearchCampaign, task_id: str, *,
    forecast: ExperimentOutcomeForecast | None = None,
    prior_uncertainty: dict[str, float] | None = None,
    posterior_uncertainty: dict[str, float] | None = None) -> tuple[ResearchCampaign, dict[str, Any]]:
    _checked(c)
    if any(x["task_id"] == task_id for x in c.evaluations):
        raise ValueError("task already has a campaign evaluation")
    result = next((x for x in reversed(c.results) if x["task_id"] == task_id), None)
    if result is None:
        raise KeyError(f"no retained result for task: {task_id}")
    evaluation = evaluate_experiment_result(result, forecast=forecast,
        prior_uncertainty=prior_uncertainty, posterior_uncertainty=posterior_uncertainty)
    revised = replace(c, evaluations=c.evaluations + (evaluation,))
    revised = _event(revised, "EXPERIMENT_RESULT_EVALUATED", task_id,
        {"evaluation_status": evaluation["evaluation_status"], "brier_score": evaluation["brier_score"]})
    return _checked(revised), evaluation


def review_policy_change(c: ResearchCampaign, observations: Iterable[PolicyBenchmarkObservation], *,
    baseline_policy_id: str, candidate_policy_id: str, minimum_train_cases: int = 10,
    minimum_holdout_cases: int = 20, minimum_improvement: float = 0.01) -> tuple[ResearchCampaign, dict[str, Any]]:
    _checked(c)
    review = evaluate_policy_change(observations, baseline_policy_id=baseline_policy_id,
        candidate_policy_id=candidate_policy_id, minimum_train_cases=minimum_train_cases,
        minimum_holdout_cases=minimum_holdout_cases, minimum_improvement=minimum_improvement)
    revised = replace(c, policy_reviews=c.policy_reviews + (review,))
    revised = _event(revised, "POLICY_CHANGE_REVIEW_GATE_EVALUATED", candidate_policy_id,
        {"gate_status": review["gate_status"], "blocking_reasons": review["blocking_reasons"]})
    return _checked(revised), review


def reprioritize_with_explicit_assessments(c: ResearchCampaign,
    assessments: dict[str, dict[str, float]]) -> ResearchCampaign:
    _checked(c)
    unknown = set(assessments) - {x.candidate_id for x in c.candidates}
    if unknown:
        raise ValueError("assessments reference unknown candidates")
    revised_candidates = []
    for candidate in c.candidates:
        values = assessments.get(candidate.candidate_id)
        if values is None:
            revised_candidates.append(candidate)
            continue
        required = {"expected_information_gain", "hypothesis_relevance", "execution_feasibility", "risk"}
        if set(values) != required:
            raise ValueError("assessment must provide exactly the four declared scoring fields")
        revised_candidates.append(replace(candidate,
            expected_information_gain=values["expected_information_gain"],
            hypothesis_relevance=values["hypothesis_relevance"],
            execution_feasibility=values["execution_feasibility"], risk=values["risk"]))
    revised = replace(c, candidates=tuple(revised_candidates))
    return _checked(_event(revised, "CANDIDATE_ASSESSMENTS_UPDATED", c.campaign_id,
        {"candidate_ids": sorted(assessments), "source": "explicit_caller_assessments"}))
