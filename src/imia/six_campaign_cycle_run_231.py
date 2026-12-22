"""Milestone 231: six-campaign cycle run ledger with gated event recording.

The ledger records externally performed work; it does not execute experiments,
authenticate evidence references, or establish mathematical proof validity.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime
import hashlib
import json

from imia.six_campaign_research_cycle_230 import (
    CYCLE_STAGES,
    SixCampaignResearchCycle,
    validate_six_campaign_research_cycle,
)
from imia.verified_learning_resource_allocation_229 import PROBLEMS

EVENT_OUTCOMES = frozenset({
    "RECORDED", "BLOCKED", "INCONCLUSIVE", "REJECTED", "SUPPORTED_PENDING_REVIEW",
})


def _jsonable(value):
    if hasattr(value, "__dataclass_fields__"):
        return _jsonable(asdict(value))
    if isinstance(value, (tuple, list)):
        return [_jsonable(item) for item in value]
    if isinstance(value, dict):
        return {str(k): _jsonable(v) for k, v in value.items()}
    return value


def _digest(value):
    raw = json.dumps(_jsonable(value), sort_keys=True, separators=(",", ":"),
                     ensure_ascii=False, allow_nan=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _required(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")


def _timestamp(value):
    _required(value, "occurred_at")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("occurred_at must be ISO-8601") from exc
    if parsed.tzinfo is None:
        raise ValueError("occurred_at must include a timezone")
    return parsed


@dataclass(frozen=True)
class CampaignStageEvent:
    event_id: str
    campaign_id: str
    stage: str
    outcome: str
    occurred_at: str
    actor_ref: str
    evidence_refs: tuple[str, ...]
    rationale: str
    human_reviewer_ref: str = ""

    def validate(self):
        for field in ("event_id", "campaign_id", "stage", "outcome",
                      "occurred_at", "actor_ref", "rationale"):
            _required(getattr(self, field), field)
        _timestamp(self.occurred_at)
        if self.campaign_id not in PROBLEMS:
            raise ValueError("unknown campaign")
        if self.stage not in CYCLE_STAGES:
            raise ValueError("unknown cycle stage")
        if self.outcome not in EVENT_OUTCOMES:
            raise ValueError("unsupported event outcome")
        if not isinstance(self.evidence_refs, tuple) or any(
            not isinstance(ref, str) or not ref.strip() for ref in self.evidence_refs
        ):
            raise ValueError("evidence_refs must be a tuple of non-empty references")
        if self.stage in {"PREREGISTRATION", "EXPERIMENT_EXECUTION",
                          "EVIDENCE_AND_COUNTEREXAMPLE_REVIEW",
                          "INDEPENDENT_REPRODUCTION"} and not self.evidence_refs:
            raise ValueError("this stage requires at least one artifact reference")
        if self.stage == "HUMAN_ADJUDICATION":
            _required(self.human_reviewer_ref, "human_reviewer_ref")
        return self


@dataclass(frozen=True)
class CampaignCycleRun:
    campaign_id: str
    approved_candidate_ids: tuple[str, ...]
    completed_stages: tuple[str, ...]
    pending_stages: tuple[str, ...]
    run_status: str
    blockers: tuple[str, ...]
    next_required_action: str
    recorded_event_ids: tuple[str, ...]


@dataclass(frozen=True)
class SixCampaignCycleRun:
    run_id: str
    source_cycle_sha256: str
    campaign_runs: tuple[CampaignCycleRun, ...]
    campaign_count: int
    completed_campaign_ids: tuple[str, ...]
    blocked_campaign_ids: tuple[str, ...]
    run_status: str
    events_sha256: str
    proof_validity: str
    theorem_resolution: str
    claim_state_mutated: bool
    run_sha256: str


def build_six_campaign_cycle_run(
    cycle: SixCampaignResearchCycle,
    events: tuple[CampaignStageEvent, ...] = (),
    *,
    run_id: str,
) -> SixCampaignCycleRun:
    """Apply supplied stage-event records to all six campaign queues."""
    validate_six_campaign_research_cycle(cycle)
    _required(run_id, "run_id")
    if not isinstance(events, tuple):
        raise ValueError("events must be supplied as a tuple")
    event_ids = [event.event_id for event in events]
    if len(set(event_ids)) != len(event_ids):
        raise ValueError("duplicate event_id")
    for event in events:
        event.validate()

    campaign_runs = []
    completed_campaigns = []
    blocked_campaigns = []
    for campaign in cycle.campaign_cycles:
        blockers = list(campaign.blockers)
        if not campaign.approved_candidate_ids and "NO_APPROVED_CANDIDATES_FOR_CAMPAIGN" not in blockers:
            blockers.append("NO_APPROVED_CANDIDATES_FOR_CAMPAIGN")
        if campaign.campaign_status == "BLOCKED":
            campaign_runs.append(CampaignCycleRun(
                campaign_id=campaign.campaign_id,
                approved_candidate_ids=campaign.approved_candidate_ids,
                completed_stages=(),
                pending_stages=CYCLE_STAGES,
                run_status="BLOCKED",
                blockers=tuple(blockers),
                next_required_action=campaign.next_required_action,
                recorded_event_ids=(),
            ))
            blocked_campaigns.append(campaign.campaign_id)
            continue

        campaign_events = tuple(e for e in events if e.campaign_id == campaign.campaign_id)
        completed = ["ALLOCATION_INTAKE"]
        recorded_ids = []
        for stage_index, stage in enumerate(CYCLE_STAGES[1:], start=1):
            stage_events = tuple(e for e in campaign_events if e.stage == stage)
            if not stage_events:
                break
            event = stage_events[-1]
            recorded_ids.extend(e.event_id for e in stage_events)
            if event.outcome != "RECORDED":
                blockers.append(f"{stage}_{event.outcome}")
                break
            if stage == "VERIFIED_LEARNING_FEEDBACK":
                prior = set(completed)
                required_prior = set(CYCLE_STAGES[:-1])
                if not required_prior.issubset(prior):
                    blockers.append("ALL_PRIOR_STAGES_REQUIRED")
                    break
            completed.append(stage)

        pending = CYCLE_STAGES[len(completed):]
        if not pending and not blockers:
            status = "CYCLE_EVENTS_RECORDED_PENDING_EXTERNAL_VERIFICATION"
            next_action = "Verify source artifacts independently and obtain human sign-off."
            completed_campaigns.append(campaign.campaign_id)
        elif blockers:
            status = "BLOCKED"
            next_action = "Resolve the recorded blocker with independently reviewable evidence."
            blocked_campaigns.append(campaign.campaign_id)
        elif len(completed) == 1:
            status = "AWAITING_PREREGISTRATION"
            next_action = "Record protocol, hypothesis version, baseline, metrics, and thresholds before execution."
            blocked_campaigns.append(campaign.campaign_id)
        else:
            status = "IN_PROGRESS_EVENTS_RECORDED"
            next_action = f"Record the next required stage: {pending[0]}."
        campaign_runs.append(CampaignCycleRun(
            campaign_id=campaign.campaign_id,
            approved_candidate_ids=campaign.approved_candidate_ids,
            completed_stages=tuple(completed),
            pending_stages=tuple(pending),
            run_status=status,
            blockers=tuple(blockers),
            next_required_action=next_action,
            recorded_event_ids=tuple(recorded_ids),
        ))

    if len(completed_campaigns) == len(PROBLEMS):
        run_status = "ALL_SIX_CYCLES_RECORDED_PENDING_VERIFICATION"
    elif len(blocked_campaigns) == len(PROBLEMS):
        run_status = "ALL_SIX_CAMPAIGNS_BLOCKED_OR_AWAITING_PREREGISTRATION"
    else:
        run_status = "PARTIAL_CYCLE_PROGRESS"

    fields = dict(
        run_id=run_id,
        source_cycle_sha256=cycle.cycle_sha256,
        campaign_runs=tuple(campaign_runs),
        campaign_count=len(campaign_runs),
        completed_campaign_ids=tuple(completed_campaigns),
        blocked_campaign_ids=tuple(blocked_campaigns),
        run_status=run_status,
        events_sha256=_digest(events),
        proof_validity="NOT_VERIFIED",
        theorem_resolution="NOT_ASSESSED",
        claim_state_mutated=False,
    )
    return SixCampaignCycleRun(**fields, run_sha256=_digest(fields))


def validate_six_campaign_cycle_run(run: SixCampaignCycleRun) -> bool:
    if not isinstance(run, SixCampaignCycleRun):
        raise ValueError("SixCampaignCycleRun required")
    if run.campaign_count != len(PROBLEMS):
        raise ValueError("run must include all six campaigns")
    ids = tuple(row.campaign_id for row in run.campaign_runs)
    if ids != PROBLEMS:
        raise ValueError("campaign coverage or canonical ordering mismatch")
    if (run.proof_validity, run.theorem_resolution, run.claim_state_mutated) != (
        "NOT_VERIFIED", "NOT_ASSESSED", False
    ):
        raise ValueError("cycle run cannot promote proof or theorem state")
    completed = tuple(row.campaign_id for row in run.campaign_runs
                      if row.run_status == "CYCLE_EVENTS_RECORDED_PENDING_EXTERNAL_VERIFICATION")
    blocked = tuple(row.campaign_id for row in run.campaign_runs
                    if row.run_status in {"BLOCKED", "AWAITING_PREREGISTRATION"})
    if completed != run.completed_campaign_ids or blocked != run.blocked_campaign_ids:
        raise ValueError("campaign run summaries do not match campaign records")
    payload = {k: v for k, v in asdict(run).items() if k != "run_sha256"}
    if _digest(payload) != run.run_sha256:
        raise ValueError("cycle run digest mismatch")
    return True
