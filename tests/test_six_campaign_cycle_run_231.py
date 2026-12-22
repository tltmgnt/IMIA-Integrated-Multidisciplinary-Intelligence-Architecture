"""Synthetic tests for IMIA milestone 231."""
from dataclasses import replace
import pytest

from imia.six_campaign_research_cycle_230 import (
    CampaignCycle, SixCampaignResearchCycle, CYCLE_STAGES, _digest as cycle_digest,
)
from imia.six_campaign_cycle_run_231 import (
    CampaignStageEvent, build_six_campaign_cycle_run,
    validate_six_campaign_cycle_run,
)
from imia.verified_learning_resource_allocation_229 import PROBLEMS


def cycle(ready=True):
    rows = []
    for campaign in PROBLEMS:
        rows.append(CampaignCycle(
            campaign, (f"{campaign}-candidate",) if ready else (),
            "READY_FOR_PREREGISTRATION" if ready else "BLOCKED",
            ("ALLOCATION_INTAKE",) if ready else (),
            CYCLE_STAGES[1:] if ready else CYCLE_STAGES,
            () if ready else ("NO_APPROVED_CANDIDATES_FOR_CAMPAIGN",),
            "Register preregistration." if ready else "Remediate candidate approval.",
        ))
    fields = dict(
        cycle_id="cycle-230", created_at="2026-12-22T00:00:00Z",
        source_allocation_sha256="a" * 64, campaign_cycles=tuple(rows),
        campaign_count=6,
        ready_campaign_ids=PROBLEMS if ready else (),
        blocked_campaign_ids=() if ready else PROBLEMS,
        cycle_status="READY_FOR_SIX_CAMPAIGN_PREREGISTRATION" if ready else "BLOCKED",
        experiment_execution_started=False, evidence_verification_completed=False,
        human_adjudication_completed=False, proof_validity="NOT_VERIFIED",
        theorem_resolution="NOT_ASSESSED", claim_state_mutated=False,
    )
    return SixCampaignResearchCycle(**fields, cycle_sha256=cycle_digest(fields))


def event(campaign, stage, outcome="RECORDED", evidence=("artifact://fixture",), reviewer=""):
    return CampaignStageEvent(
        f"{campaign}-{stage}", campaign, stage, outcome,
        "2026-12-22T10:00:00Z", "actor://researcher", evidence,
        "Synthetic fixture event; not a real experiment result.", reviewer,
    )


def run(source=None, events=()):
    return build_six_campaign_cycle_run(source or cycle(), events, run_id="run-231-test")


def test_run_includes_all_six_campaigns():
    result = run()
    assert tuple(row.campaign_id for row in result.campaign_runs) == PROBLEMS
    assert result.campaign_count == 6
    assert validate_six_campaign_cycle_run(result)


def test_no_events_means_each_ready_campaign_awaits_preregistration():
    result = run()
    assert result.run_status == "ALL_SIX_CAMPAIGNS_BLOCKED_OR_AWAITING_PREREGISTRATION"
    assert all(row.run_status == "AWAITING_PREREGISTRATION" for row in result.campaign_runs)


def test_campaigns_without_approved_candidates_remain_blocked():
    result = run(cycle(ready=False))
    assert result.blocked_campaign_ids == PROBLEMS
    assert all(row.run_status == "BLOCKED" for row in result.campaign_runs)


def test_preregistration_event_advances_only_its_campaign():
    campaign = PROBLEMS[0]
    result = run(events=(event(campaign, "PREREGISTRATION"),))
    first = result.campaign_runs[0]
    assert first.completed_stages == ("ALLOCATION_INTAKE", "PREREGISTRATION")
    assert first.pending_stages[0] == "EXPERIMENT_EXECUTION"
    assert all(row.completed_stages == ("ALLOCATION_INTAKE",) for row in result.campaign_runs[1:])


def test_execution_cannot_be_recorded_without_preregistration():
    campaign = PROBLEMS[0]
    result = run(events=(event(campaign, "EXPERIMENT_EXECUTION"),))
    assert result.campaign_runs[0].run_status == "AWAITING_PREREGISTRATION"


def test_evidence_stages_require_artifact_references():
    with pytest.raises(ValueError):
        event(PROBLEMS[0], "PREREGISTRATION", evidence=()).validate()


def test_human_adjudication_requires_reviewer_reference():
    with pytest.raises(ValueError):
        event(PROBLEMS[0], "HUMAN_ADJUDICATION", reviewer="").validate()


def test_timestamp_must_include_timezone():
    bad = replace(event(PROBLEMS[0], "PREREGISTRATION"), occurred_at="2026-12-22T10:00:00")
    with pytest.raises(ValueError):
        bad.validate()


def test_duplicate_event_ids_rejected():
    e = event(PROBLEMS[0], "PREREGISTRATION")
    with pytest.raises(ValueError):
        run(events=(e, e))


def test_blocked_stage_prevents_advancement():
    campaign = PROBLEMS[0]
    events = (
        event(campaign, "PREREGISTRATION"),
        event(campaign, "EXPERIMENT_EXECUTION", outcome="BLOCKED"),
        event(campaign, "EVIDENCE_AND_COUNTEREXAMPLE_REVIEW"),
    )
    result = run(events=events)
    first = result.campaign_runs[0]
    assert "EXPERIMENT_EXECUTION_BLOCKED" in first.blockers
    assert "EVIDENCE_AND_COUNTEREXAMPLE_REVIEW" in first.pending_stages


def test_all_stages_recorded_are_still_pending_external_verification():
    campaign = PROBLEMS[0]
    events = tuple(event(campaign, stage, reviewer="reviewer://human" if stage == "HUMAN_ADJUDICATION" else "")
                   for stage in CYCLE_STAGES[1:])
    result = run(events=events)
    assert result.completed_campaign_ids == (campaign,)
    assert result.campaign_runs[0].run_status == "CYCLE_EVENTS_RECORDED_PENDING_EXTERNAL_VERIFICATION"


def test_proof_state_cannot_be_promoted_even_with_valid_digest():
    result = run()
    bad = replace(result, theorem_resolution="SOLVED")
    fields = {k: v for k, v in bad.__dict__.items() if k != "run_sha256"}
    bad = replace(bad, run_sha256=cycle_digest(fields))
    with pytest.raises(ValueError):
        validate_six_campaign_cycle_run(bad)


def test_tampering_detected():
    result = run()
    bad = replace(result, run_status="ALL_SIX_CYCLES_RECORDED_PENDING_VERIFICATION")
    fields = {k: v for k, v in bad.__dict__.items() if k != "run_sha256"}
    bad = replace(bad, run_sha256=cycle_digest(fields))
    with pytest.raises(ValueError):
        validate_six_campaign_cycle_run(bad)
