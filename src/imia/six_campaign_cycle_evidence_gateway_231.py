"""Milestone 231: preregistration, execution-event, evidence-review and human-adjudication gateway.

This is an auditable record gateway. Execution and evidence are submitted by
authorized external actors; this module does not run experiments or authenticate
the identity of actors or external artifacts.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime
import hashlib
import json

from imia.six_campaign_research_cycle_230 import (
    SixCampaignResearchCycle, validate_six_campaign_research_cycle,
)

EVIDENCE_STATES = frozenset({
    "MISSING", "UNVERIFIED", "STRUCTURALLY_VALID",
    "INDEPENDENTLY_REPRODUCED", "REJECTED", "INCONCLUSIVE",
})
HUMAN_DECISIONS = frozenset({
    "SUPPORTED_FOR_LEARNING", "REJECTED", "FURTHER_TESTING",
})


def _jsonable(value):
    if hasattr(value, "__dataclass_fields__"):
        return _jsonable(asdict(value))
    if isinstance(value, (tuple, list)):
        return [_jsonable(x) for x in value]
    if isinstance(value, dict):
        return {str(k): _jsonable(v) for k, v in value.items()}
    return value


def _digest(value):
    raw = json.dumps(_jsonable(value), sort_keys=True, separators=(",", ":"),
                     ensure_ascii=False, allow_nan=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _required(value, name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a non-empty string")


def _timestamp(value, name):
    _required(value, name)
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"{name} must be an ISO-8601 timestamp") from exc
    if parsed.tzinfo is None:
        raise ValueError(f"{name} must include a timezone")
    return parsed


def _campaign(cycle, campaign_id, candidate_id):
    validate_six_campaign_research_cycle(cycle)
    _required(campaign_id, "campaign_id")
    _required(candidate_id, "candidate_id")
    row = next((x for x in cycle.campaign_cycles if x.campaign_id == campaign_id), None)
    if row is None:
        raise ValueError("campaign is not part of the six-campaign cycle")
    if row.campaign_status != "READY_FOR_PREREGISTRATION":
        raise ValueError("campaign is blocked or not ready for preregistration")
    if candidate_id not in row.approved_candidate_ids:
        raise ValueError("candidate is not approved for this campaign")
    return row


@dataclass(frozen=True)
class Preregistration:
    preregistration_id: str
    cycle_sha256: str
    campaign_id: str
    candidate_id: str
    hypothesis_version: str
    hypothesis_sha256: str
    protocol_ref: str
    protocol_sha256: str
    baseline_definition: str
    metrics: tuple[str, ...]
    acceptance_thresholds: tuple[str, ...]
    control_strategy: str
    registered_at: str
    researcher_ref: str
    reviewer_ref: str
    allocation_approval_ref: str
    preregistration_sha256: str


@dataclass(frozen=True)
class ExecutionSubmission:
    execution_id: str
    preregistration_sha256: str
    started_at: str
    ended_at: str
    environment_digest: str
    configuration_digest: str
    resource_consumption_ref: str
    raw_result_refs: tuple[str, ...]
    deviations: tuple[str, ...]
    errors: tuple[str, ...]
    actor_ref: str
    execution_submission_sha256: str


@dataclass(frozen=True)
class EvidenceAssessment:
    execution_sha256: str
    evidence_state: str
    evidence_refs: tuple[str, ...]
    structural_checks: tuple[str, ...]
    reproduction_ref: str
    independent_reviewer_ref: str
    counterexample_refs: tuple[str, ...]
    limitations: tuple[str, ...]
    assessment_sha256: str


@dataclass(frozen=True)
class HumanAdjudication:
    assessment_sha256: str
    decision: str
    rationale: str
    reviewer_ref: str
    decided_at: str
    approved_learning_record: bool
    adjudication_sha256: str


def create_preregistration(
    cycle: SixCampaignResearchCycle, *, preregistration_id: str,
    campaign_id: str, candidate_id: str, hypothesis_version: str,
    hypothesis_sha256: str, protocol_ref: str, protocol_sha256: str,
    baseline_definition: str, metrics: tuple[str, ...],
    acceptance_thresholds: tuple[str, ...], control_strategy: str,
    registered_at: str, researcher_ref: str, reviewer_ref: str,
    allocation_approval_ref: str,
) -> Preregistration:
    _campaign(cycle, campaign_id, candidate_id)
    for name, value in (
        ("preregistration_id", preregistration_id),
        ("hypothesis_version", hypothesis_version),
        ("hypothesis_sha256", hypothesis_sha256),
        ("protocol_ref", protocol_ref), ("protocol_sha256", protocol_sha256),
        ("baseline_definition", baseline_definition),
        ("control_strategy", control_strategy), ("researcher_ref", researcher_ref),
        ("reviewer_ref", reviewer_ref), ("allocation_approval_ref", allocation_approval_ref),
    ):
        _required(value, name)
    _timestamp(registered_at, "registered_at")
    if researcher_ref == reviewer_ref:
        raise ValueError("preregistration researcher and reviewer must be distinct")
    for name, values in (("metrics", metrics), ("acceptance_thresholds", acceptance_thresholds)):
        if not isinstance(values, tuple) or not values or any(
            not isinstance(x, str) or not x.strip() for x in values
        ):
            raise ValueError(f"{name} must be a non-empty tuple of strings")
    fields = dict(
        preregistration_id=preregistration_id, cycle_sha256=cycle.cycle_sha256,
        campaign_id=campaign_id, candidate_id=candidate_id,
        hypothesis_version=hypothesis_version, hypothesis_sha256=hypothesis_sha256,
        protocol_ref=protocol_ref, protocol_sha256=protocol_sha256,
        baseline_definition=baseline_definition, metrics=metrics,
        acceptance_thresholds=acceptance_thresholds, control_strategy=control_strategy,
        registered_at=registered_at, researcher_ref=researcher_ref,
        reviewer_ref=reviewer_ref, allocation_approval_ref=allocation_approval_ref,
    )
    return Preregistration(**fields, preregistration_sha256=_digest(fields))


def validate_preregistration(record: Preregistration) -> bool:
    fields = {k: v for k, v in asdict(record).items() if k != "preregistration_sha256"}
    if _digest(fields) != record.preregistration_sha256:
        raise ValueError("preregistration digest mismatch")
    if record.researcher_ref == record.reviewer_ref:
        raise ValueError("preregistration review is not independent")
    return True


def submit_execution(
    preregistration: Preregistration, *, execution_id: str, started_at: str,
    ended_at: str, environment_digest: str, configuration_digest: str,
    resource_consumption_ref: str, raw_result_refs: tuple[str, ...],
    deviations: tuple[str, ...], errors: tuple[str, ...], actor_ref: str,
) -> ExecutionSubmission:
    validate_preregistration(preregistration)
    for name, value in (
        ("execution_id", execution_id), ("environment_digest", environment_digest),
        ("configuration_digest", configuration_digest),
        ("resource_consumption_ref", resource_consumption_ref), ("actor_ref", actor_ref),
    ):
        _required(value, name)
    start, end = _timestamp(started_at, "started_at"), _timestamp(ended_at, "ended_at")
    if end < start:
        raise ValueError("execution end precedes start")
    if not isinstance(raw_result_refs, tuple) or not raw_result_refs or any(
        not isinstance(x, str) or not x.strip() for x in raw_result_refs
    ):
        raise ValueError("at least one raw result artifact reference is required")
    for name, values in (("deviations", deviations), ("errors", errors)):
        if not isinstance(values, tuple) or any(not isinstance(x, str) or not x.strip() for x in values):
            raise ValueError(f"{name} must be a tuple of non-empty strings")
    fields = dict(
        execution_id=execution_id, preregistration_sha256=preregistration.preregistration_sha256,
        started_at=started_at, ended_at=ended_at, environment_digest=environment_digest,
        configuration_digest=configuration_digest, resource_consumption_ref=resource_consumption_ref,
        raw_result_refs=raw_result_refs, deviations=deviations, errors=errors, actor_ref=actor_ref,
    )
    return ExecutionSubmission(**fields, execution_submission_sha256=_digest(fields))


def assess_evidence(
    execution: ExecutionSubmission, *, evidence_state: str,
    evidence_refs: tuple[str, ...], structural_checks: tuple[str, ...],
    reproduction_ref: str = "", independent_reviewer_ref: str = "",
    counterexample_refs: tuple[str, ...] = (), limitations: tuple[str, ...] = (),
) -> EvidenceAssessment:
    if _digest({k: v for k, v in asdict(execution).items()
                if k != "execution_submission_sha256"}) != execution.execution_submission_sha256:
        raise ValueError("execution submission digest mismatch")
    if evidence_state not in EVIDENCE_STATES:
        raise ValueError("unknown evidence state")
    for name, values in (("evidence_refs", evidence_refs),
                         ("structural_checks", structural_checks),
                         ("counterexample_refs", counterexample_refs),
                         ("limitations", limitations)):
        if not isinstance(values, tuple) or any(not isinstance(x, str) or not x.strip() for x in values):
            raise ValueError(f"{name} must be tuples of non-empty strings")
    if evidence_state in {"STRUCTURALLY_VALID", "INDEPENDENTLY_REPRODUCED"} and not structural_checks:
        raise ValueError("structural validity requires recorded structural checks")
    if evidence_state == "INDEPENDENTLY_REPRODUCED":
        _required(reproduction_ref, "reproduction_ref")
        _required(independent_reviewer_ref, "independent_reviewer_ref")
        if independent_reviewer_ref == execution.actor_ref:
            raise ValueError("independent reviewer must differ from execution actor")
    if evidence_state == "MISSING" and evidence_refs:
        raise ValueError("MISSING evidence state cannot include evidence references")
    fields = dict(
        execution_sha256=execution.execution_submission_sha256,
        evidence_state=evidence_state, evidence_refs=evidence_refs,
        structural_checks=structural_checks, reproduction_ref=reproduction_ref,
        independent_reviewer_ref=independent_reviewer_ref,
        counterexample_refs=counterexample_refs, limitations=limitations,
    )
    return EvidenceAssessment(**fields, assessment_sha256=_digest(fields))


def adjudicate_evidence(
    assessment: EvidenceAssessment, *, decision: str, rationale: str,
    reviewer_ref: str, decided_at: str,
) -> HumanAdjudication:
    if decision not in HUMAN_DECISIONS:
        raise ValueError("unknown human adjudication decision")
    _required(rationale, "rationale")
    _required(reviewer_ref, "reviewer_ref")
    _timestamp(decided_at, "decided_at")
    if assessment.evidence_state in {"MISSING", "UNVERIFIED", "REJECTED", "INCONCLUSIVE"}:
        if decision == "SUPPORTED_FOR_LEARNING":
            raise ValueError("this evidence state cannot be approved for verified learning")
    if assessment.evidence_state == "STRUCTURALLY_VALID" and decision == "SUPPORTED_FOR_LEARNING":
        raise ValueError("structural validation alone is not independent reproduction")
    if assessment.evidence_state == "INDEPENDENTLY_REPRODUCED":
        if reviewer_ref == assessment.independent_reviewer_ref:
            raise ValueError("adjudicator must be distinct from independent reproducer")
    fields = dict(
        assessment_sha256=assessment.assessment_sha256, decision=decision,
        rationale=rationale, reviewer_ref=reviewer_ref, decided_at=decided_at,
        approved_learning_record=(
            decision == "SUPPORTED_FOR_LEARNING"
            and assessment.evidence_state == "INDEPENDENTLY_REPRODUCED"
        ),
    )
    return HumanAdjudication(**fields, adjudication_sha256=_digest(fields))


def validate_adjudication(record: HumanAdjudication) -> bool:
    fields = {k: v for k, v in asdict(record).items() if k != "adjudication_sha256"}
    if _digest(fields) != record.adjudication_sha256:
        raise ValueError("adjudication digest mismatch")
    if record.approved_learning_record and record.decision != "SUPPORTED_FOR_LEARNING":
        raise ValueError("learning approval conflicts with human decision")
    return True
