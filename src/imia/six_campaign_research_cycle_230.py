"""Milestone 230: coordinated, auditable research-cycle orchestration for all six campaigns.

This module creates a cycle plan and per-campaign work queues. It does not run
experiments, authenticate external evidence, or validate mathematical proofs.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import json

from imia.verified_learning_resource_allocation_229 import (
    PROBLEMS,
    ResearchResourceAllocationPortfolio,
    validate_research_resource_allocation,
)

CYCLE_STAGES = (
    "ALLOCATION_INTAKE",
    "HYPOTHESIS_AND_PROTOCOL_REVIEW",
    "PREREGISTRATION",
    "EXPERIMENT_EXECUTION",
    "EVIDENCE_AND_COUNTEREXAMPLE_REVIEW",
    "INDEPENDENT_REPRODUCTION",
    "HUMAN_ADJUDICATION",
    "VERIFIED_LEARNING_FEEDBACK",
)


def _jsonable(value):
    if hasattr(value, "__dataclass_fields__"):
        return _jsonable(asdict(value))
    if isinstance(value, (tuple, list)):
        return [_jsonable(item) for item in value]
    if isinstance(value, dict):
        return {str(key): _jsonable(item) for key, item in value.items()}
    return value


def _digest(value):
    payload = json.dumps(
        _jsonable(value), sort_keys=True, separators=(",", ":"),
        ensure_ascii=False, allow_nan=False,
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def _required(value, name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a non-empty string")


@dataclass(frozen=True)
class CampaignCycle:
    campaign_id: str
    approved_candidate_ids: tuple[str, ...]
    campaign_status: str
    completed_stages: tuple[str, ...]
    pending_stages: tuple[str, ...]
    blockers: tuple[str, ...]
    next_required_action: str


@dataclass(frozen=True)
class SixCampaignResearchCycle:
    cycle_id: str
    created_at: str
    source_allocation_sha256: str
    campaign_cycles: tuple[CampaignCycle, ...]
    campaign_count: int
    ready_campaign_ids: tuple[str, ...]
    blocked_campaign_ids: tuple[str, ...]
    cycle_status: str
    experiment_execution_started: bool
    evidence_verification_completed: bool
    human_adjudication_completed: bool
    proof_validity: str
    theorem_resolution: str
    claim_state_mutated: bool
    cycle_sha256: str


def build_six_campaign_research_cycle(
    allocation: ResearchResourceAllocationPortfolio,
    *,
    cycle_id: str,
    created_at: str,
) -> SixCampaignResearchCycle:
    """Create one coordinated cycle record covering every Millennium campaign."""
    validate_research_resource_allocation(allocation)
    _required(cycle_id, "cycle_id")
    _required(created_at, "created_at")

    if len(set(allocation.approved_candidate_ids)) != len(allocation.approved_candidate_ids):
        raise ValueError("allocation contains duplicate approved candidate IDs")

    approved_by_campaign = {campaign: [] for campaign in PROBLEMS}
    allocation_by_id = {row.candidate_id: row for row in allocation.allocations}
    for candidate_id in allocation.approved_candidate_ids:
        row = allocation_by_id.get(candidate_id)
        if row is None:
            raise ValueError("approved candidate is missing from allocation rows")
        if row.allocation_status != "PROPOSED_FOR_HUMAN_APPROVAL":
            raise ValueError("approved candidate is not an eligible allocation proposal")
        approved_by_campaign[row.problem_id].append(candidate_id)

    campaign_rows = []
    ready = []
    blocked = []
    for campaign_id in PROBLEMS:
        candidates = tuple(sorted(approved_by_campaign[campaign_id]))
        blockers = []
        if not allocation.allocation_approval_recorded:
            blockers.append("ALLOCATION_APPROVAL_REQUIRED")
        if not candidates:
            blockers.append("NO_APPROVED_CANDIDATES_FOR_CAMPAIGN")
        if blockers:
            status = "BLOCKED"
            next_action = (
                "Obtain explicit allocation approval and/or nominate an eligible "
                "candidate for this campaign."
            )
            blocked.append(campaign_id)
        else:
            status = "READY_FOR_PREREGISTRATION"
            next_action = (
                "Researcher reviews the hypothesis and protocol, then records "
                "a separate preregistration before any experiment is run."
            )
            ready.append(campaign_id)
        campaign_rows.append(CampaignCycle(
            campaign_id=campaign_id,
            approved_candidate_ids=candidates,
            campaign_status=status,
            completed_stages=("ALLOCATION_INTAKE",) if candidates and not blockers else (),
            pending_stages=CYCLE_STAGES[1:],
            blockers=tuple(blockers),
            next_required_action=next_action,
        ))

    if len(ready) == len(PROBLEMS):
        cycle_status = "READY_FOR_SIX_CAMPAIGN_PREREGISTRATION"
    elif ready:
        cycle_status = "PARTIALLY_READY"
    else:
        cycle_status = "BLOCKED"

    fields = dict(
        cycle_id=cycle_id,
        created_at=created_at,
        source_allocation_sha256=allocation.portfolio_sha256,
        campaign_cycles=tuple(campaign_rows),
        campaign_count=len(campaign_rows),
        ready_campaign_ids=tuple(ready),
        blocked_campaign_ids=tuple(blocked),
        cycle_status=cycle_status,
        experiment_execution_started=False,
        evidence_verification_completed=False,
        human_adjudication_completed=False,
        proof_validity="NOT_VERIFIED",
        theorem_resolution="NOT_ASSESSED",
        claim_state_mutated=False,
    )
    return SixCampaignResearchCycle(**fields, cycle_sha256=_digest(fields))


def validate_six_campaign_research_cycle(cycle: SixCampaignResearchCycle) -> bool:
    if not isinstance(cycle, SixCampaignResearchCycle):
        raise ValueError("SixCampaignResearchCycle required")
    if cycle.campaign_count != len(PROBLEMS):
        raise ValueError("cycle must cover all six campaigns")
    campaign_ids = tuple(row.campaign_id for row in cycle.campaign_cycles)
    if campaign_ids != PROBLEMS:
        raise ValueError("campaign coverage or canonical ordering mismatch")
    if (cycle.proof_validity, cycle.theorem_resolution, cycle.claim_state_mutated) != (
        "NOT_VERIFIED", "NOT_ASSESSED", False
    ):
        raise ValueError("research-cycle orchestration cannot promote proof or theorem state")
    if cycle.experiment_execution_started or cycle.evidence_verification_completed:
        raise ValueError("cycle planner cannot claim experiment execution or evidence verification")
    if cycle.human_adjudication_completed:
        raise ValueError("cycle planner cannot claim human adjudication")
    ready = tuple(row.campaign_id for row in cycle.campaign_cycles
                  if row.campaign_status == "READY_FOR_PREREGISTRATION")
    blocked = tuple(row.campaign_id for row in cycle.campaign_cycles
                    if row.campaign_status == "BLOCKED")
    if ready != cycle.ready_campaign_ids or blocked != cycle.blocked_campaign_ids:
        raise ValueError("campaign readiness summaries do not match campaign records")
    payload = {key: value for key, value in asdict(cycle).items()
               if key != "cycle_sha256"}
    if _digest(payload) != cycle.cycle_sha256:
        raise ValueError("research-cycle digest mismatch")
    return True
