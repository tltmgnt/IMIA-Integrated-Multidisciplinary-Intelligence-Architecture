"""Safe rehydration and operator-gated continuation for persisted campaigns.

Recovery validates stored structure and lineage. It never executes interrupted
work, registers hypotheses/candidates, or promotes evidence automatically.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

from imia.adaptive_research import ResearchTask, add_research_task
from imia.experiment_design import ExperimentDesignCandidate
from imia.experiment_evaluation import SCHEMA as EVALUATION_SCHEMA
from imia.experiment_research_integration import ComputationalExperimentSpec
from imia.research_campaign import (
    CampaignEvent,
    ResearchCampaign,
    ResearchHypothesis,
    ResearchQuestion,
    _plan_from_dict,
    _event,
    _checked,
)

RECOVERY_SCHEMA = "imia.campaign-recovery-report.v1"
PROPOSAL_SCHEMA = "imia.campaign-follow-up-proposal.v1"


@dataclass(frozen=True)
class CampaignRecoveryReport:
    schema: str
    campaign_id: str | None
    recoverable: bool
    errors: tuple[str, ...]
    warnings: tuple[str, ...]
    queued_task_ids: tuple[str, ...]
    interrupted_task_ids: tuple[str, ...]
    completed_task_ids: tuple[str, ...]
    failed_task_ids: tuple[str, ...]
    tasks_requiring_operator_decision: tuple[str, ...]
    execution_resumed: bool = False
    experiments_rerun: bool = False
    knowledge_promoted: bool = False
    scientific_truth_established: bool = False

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _require_object(value: Any, name: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ValueError(f"{name} must be an object")
    return value


def _restore_candidate(value: Any) -> ExperimentDesignCandidate:
    item = _require_object(value, "candidate")
    spec_data = item.get("spec")
    if not isinstance(spec_data, dict):
        raise ValueError(
            f"candidate {item.get('candidate_id', '<unknown>')} has no complete "
            "computational experiment spec; re-register this candidate explicitly"
        )
    required_spec = {
        "task_id", "question", "problem", "max_states", "software_version",
        "environment", "estimated_cost",
    }
    missing = sorted(required_spec - set(spec_data))
    if missing:
        raise ValueError(
            f"candidate {item.get('candidate_id', '<unknown>')} has incomplete "
            f"spec fields {missing}; re-register this candidate explicitly"
        )
    spec = ComputationalExperimentSpec(
        task_id=spec_data["task_id"],
        question=spec_data["question"],
        problem=spec_data["problem"],
        max_states=spec_data["max_states"],
        software_version=spec_data["software_version"],
        environment=spec_data["environment"],
        estimated_cost=spec_data["estimated_cost"],
    )
    assessments = _require_object(item.get("declared_assessments"), "declared_assessments")
    names = (
        "expected_information_gain", "hypothesis_relevance",
        "execution_feasibility", "risk",
    )
    if set(assessments) != set(names):
        raise ValueError(f"candidate {item.get('candidate_id')} has invalid assessment fields")
    candidate = ExperimentDesignCandidate(
        candidate_id=item["candidate_id"],
        hypothesis_id=item["hypothesis_id"],
        spec=spec,
        assumptions=tuple(item["assumptions"]),
        variables=tuple(item["variables"]),
        expected_outcomes=tuple(item["expected_outcomes"]),
        measured_outputs=tuple(item["measured_outputs"]),
        **{name: assessments[name] for name in names},
    )
    errors = candidate.validate()
    if errors:
        raise ValueError(f"candidate {candidate.candidate_id}: " + "; ".join(errors))
    if item.get("task_id") != spec.task_id:
        raise ValueError(f"candidate {candidate.candidate_id}: task_id/spec mismatch")
    return candidate


def restore_campaign(payload: dict[str, Any]) -> tuple[ResearchCampaign | None, CampaignRecoveryReport]:
    """Reconstruct a validated campaign or fail closed with actionable diagnostics."""
    errors: list[str] = []
    warnings: list[str] = []
    campaign_id = payload.get("campaign_id") if isinstance(payload, dict) else None
    try:
        data = _require_object(payload, "campaign snapshot")
        if data.get("schema") != "imia.research-campaign.v1":
            raise ValueError("unsupported campaign schema")
        plan_data = _require_object(data.get("plan"), "plan")
        plan = _plan_from_dict(plan_data)
        questions = tuple(ResearchQuestion(**_require_object(x, "question")) for x in data["questions"])
        hypotheses = tuple(
            ResearchHypothesis(
                **{
                    **_require_object(x, "hypothesis"),
                    "assumptions": tuple(
                        _require_object(x, "hypothesis").get("assumptions", ())
                    ),
                }
            )
            for x in data["hypotheses"]
        )
        candidates = tuple(_restore_candidate(x) for x in data["candidates"])
        events = tuple(CampaignEvent(**_require_object(x, "event")) for x in data["events"])
        campaign = ResearchCampaign(
            campaign_id=data["campaign_id"],
            plan=plan,
            questions=questions,
            hypotheses=hypotheses,
            candidates=candidates,
            enqueued_candidate_ids=tuple(data["enqueued_candidate_ids"]),
            results=tuple(data["results"]),
            evaluations=tuple(data["evaluations"]),
            policy_reviews=tuple(data["policy_reviews"]),
            events=events,
            schema=data["schema"],
        )
        _checked(campaign)
        task_ids = {task.task_id for task in campaign.plan.tasks}
        candidate_by_task = {
            candidate.spec.task_id: candidate for candidate in campaign.candidates
        }
        enqueued_candidate_ids = set(campaign.enqueued_candidate_ids)
        enqueued_task_ids = {
            candidate.spec.task_id
            for candidate in campaign.candidates
            if candidate.candidate_id in enqueued_candidate_ids
        }
        seen_result_task_ids: set[str] = set()
        for result in campaign.results:
            result_task_id = result.get("task_id")
            if result_task_id not in task_ids:
                raise ValueError("result references an unknown task")
            if result_task_id not in candidate_by_task:
                raise ValueError(f"result {result_task_id} has no candidate lineage")
            if result_task_id not in enqueued_task_ids:
                raise ValueError(
                    f"result {result_task_id} references a candidate that was never enqueued"
                )
            if result_task_id in seen_result_task_ids:
                raise ValueError(f"duplicate result for task {result_task_id}")
            seen_result_task_ids.add(result_task_id)
        result_task_ids = {result.get("task_id") for result in campaign.results}
        seen_evaluation_task_ids: set[str] = set()
        for evaluation in campaign.evaluations:
            if evaluation.get("schema") != EVALUATION_SCHEMA:
                raise ValueError("unsupported evaluation schema")
            task_id = evaluation.get("task_id")
            if task_id not in result_task_ids:
                raise ValueError(f"evaluation {task_id} has no retained result")
            if task_id in seen_evaluation_task_ids:
                raise ValueError(f"duplicate evaluation for task {task_id}")
            seen_evaluation_task_ids.add(task_id)
        task_states = {task.status for task in campaign.plan.tasks}
        if "RUNNING" in task_states:
            warnings.append(
                "RUNNING tasks are treated as interrupted at recovery time; "
                "no experiment was resumed or replayed"
            )
        queued = tuple(t.task_id for t in campaign.plan.tasks if t.status == "QUEUED")
        interrupted = tuple(t.task_id for t in campaign.plan.tasks if t.status == "RUNNING")
        completed = tuple(t.task_id for t in campaign.plan.tasks if t.status == "COMPLETED")
        failed = tuple(t.task_id for t in campaign.plan.tasks if t.status == "FAILED")
        report = CampaignRecoveryReport(
            RECOVERY_SCHEMA, campaign.campaign_id, True, (), tuple(warnings),
            queued, interrupted, completed, failed, interrupted,
        )
        return campaign, report
    except (AttributeError, KeyError, TypeError, ValueError) as exc:
        errors.append(str(exc))
        report = CampaignRecoveryReport(
            RECOVERY_SCHEMA,
            campaign_id if isinstance(campaign_id, str) else None,
            False, tuple(errors), tuple(warnings), (), (), (), (), (),
        )
        return None, report


def propose_follow_ups(campaign: ResearchCampaign) -> tuple[dict[str, Any], ...]:
    """Create evidence-linked suggestions only; does not mutate the campaign."""
    _checked(campaign)
    evaluations = {item["task_id"]: item for item in campaign.evaluations}
    proposals = []
    for result in campaign.results:
        task_id = result["task_id"]
        evaluation = evaluations.get(task_id)
        outcome = result.get("outcome", "UNKNOWN")
        evidence_refs = [f"result:{task_id}"]
        if result.get("result_digest"):
            evidence_refs.append(f"sha256:{result['result_digest']}")
        if evaluation is not None:
            evidence_refs.append(f"evaluation:{task_id}")
        if outcome in {"EXECUTION_FAILED", "REPLAY_INVALID", "REPLAY_DIVERGED"}:
            question = f"Investigate and independently diagnose the retained {outcome} for task {task_id}."
        elif outcome == "REPRODUCED_NO_FEASIBLE_CANDIDATE":
            question = f"Assess the encoded search-space limits and alternative assumptions for task {task_id}."
        else:
            question = f"Assess the scope and independent reproducibility of the computational result for task {task_id}."
        proposals.append({
            "schema": PROPOSAL_SCHEMA,
            "proposal_id": f"{campaign.campaign_id}:{task_id}:follow-up",
            "campaign_id": campaign.campaign_id,
            "parent_task_id": task_id,
            "question": question,
            "task_type": "EVIDENCE_REVIEW",
            "priority": 0,
            "estimated_cost": 1.0,
            "evidence_state": "UNVERIFIED",
            "observed_outcome": outcome,
            "evaluation_status": evaluation.get("evaluation_status") if evaluation else "NOT_EVALUATED",
            "evidence_refs": evidence_refs,
            "requires_explicit_acceptance": True,
            "task_registered": False,
            "execution_started": False,
            "knowledge_promoted": False,
            "scientific_truth_established": False,
        })
    return tuple(proposals)


def accept_follow_up_proposal(
    campaign: ResearchCampaign,
    proposal: dict[str, Any],
    *,
    accepted_by: str,
) -> ResearchCampaign:
    """Register a proposed follow-up after an explicit caller acceptance."""
    _checked(campaign)
    item = _require_object(proposal, "proposal")
    if item.get("schema") != PROPOSAL_SCHEMA:
        raise ValueError("unsupported follow-up proposal schema")
    if item.get("campaign_id") != campaign.campaign_id:
        raise ValueError("proposal belongs to a different campaign")
    canonical = next(
        (candidate for candidate in propose_follow_ups(campaign)
         if candidate.get("proposal_id") == item.get("proposal_id")),
        None,
    )
    if canonical is None or item != canonical:
        raise ValueError("proposal does not exactly match a current evidence-linked campaign proposal")
    if not isinstance(accepted_by, str) or not accepted_by.strip():
        raise ValueError("accepted_by must identify the accepting operator")
    parent_id = item.get("parent_task_id")
    if not any(task.task_id == parent_id for task in campaign.plan.tasks):
        raise ValueError("proposal parent task is not present in this campaign")
    refs = item.get("evidence_refs")
    if not isinstance(refs, list) or not refs or any(not isinstance(x, str) or not x for x in refs):
        raise ValueError("proposal must retain non-empty evidence references")
    task = ResearchTask(
        task_id=item["proposal_id"],
        question=item["question"],
        task_type=item.get("task_type", "FOLLOW_UP"),
        priority=item.get("priority", 0),
        estimated_cost=item.get("estimated_cost", 1.0),
        parent_task_id=parent_id,
        evidence_state=item.get("evidence_state", "UNVERIFIED"),
    )
    plan = add_research_task(campaign.plan, task)
    revised = ResearchCampaign(
        campaign_id=campaign.campaign_id,
        plan=plan,
        questions=campaign.questions,
        hypotheses=campaign.hypotheses,
        candidates=campaign.candidates,
        enqueued_candidate_ids=campaign.enqueued_candidate_ids,
        results=campaign.results,
        evaluations=campaign.evaluations,
        policy_reviews=campaign.policy_reviews,
        events=campaign.events,
        schema=campaign.schema,
    )
    revised = _event(revised, "FOLLOW_UP_PROPOSAL_ACCEPTED", task.task_id, {
        "accepted_by": accepted_by,
        "parent_task_id": parent_id,
        "evidence_refs": refs,
    })
    return _checked(revised)


def load_and_restore_campaign(
    store: Any,
    campaign_id: str,
    *,
    version: int | None = None,
) -> tuple[Any, ResearchCampaign | None, CampaignRecoveryReport]:
    """Load through W3.17 integrity checks, then perform W3.18 semantic recovery.

    The store is expected to expose CampaignStore.load(). Its digest validation
    occurs before this function receives the snapshot payload.
    """
    if not hasattr(store, "load") or not callable(store.load):
        raise TypeError("store must expose a callable load(campaign_id, version=...)")
    snapshot = store.load(campaign_id, version=version)
    campaign, report = restore_campaign(snapshot.payload)
    if report.campaign_id != campaign_id:
        failed = CampaignRecoveryReport(
            RECOVERY_SCHEMA, campaign_id, False,
            ("loaded snapshot campaign ID does not match requested ID",),
            report.warnings, (), (), (), (), (),
        )
        return snapshot, None, failed
    return snapshot, campaign, report
