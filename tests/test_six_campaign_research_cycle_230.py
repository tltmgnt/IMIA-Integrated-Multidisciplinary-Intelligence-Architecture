"""Synthetic tests for IMIA milestone 230."""
from dataclasses import replace
import pytest

from imia.verified_learning_resource_allocation_229 import (
    CandidateAllocation, ResearchResourceAllocationPortfolio, _digest,
)
from imia.six_campaign_research_cycle_230 import (
    CYCLE_STAGES, build_six_campaign_research_cycle,
    validate_six_campaign_research_cycle,
)

PROBLEMS = (
    "riemann_hypothesis", "p_vs_np", "navier_stokes",
    "yang_mills", "birch_swinnerton_dyer", "hodge_conjecture",
)


def allocation(*, approved=True, include_all=True):
    rows = []
    ids = ("C1", "C2", "C3", "C4", "C5", "C6") if include_all else ("C1",)
    for candidate_id, campaign_id in zip(ids, PROBLEMS):
        rows.append(CandidateAllocation(
            candidate_id, campaign_id, 80.0, 0.0, 80.0, 10.0, 2,
            "PROPOSED_FOR_HUMAN_APPROVAL", (), "fixture",
        ))
    approved_ids = ids if approved else ()
    fields = dict(
        source_strategy_sha256="a" * 64,
        source_feedback_sha256="b" * 64,
        attestations_sha256="c" * 64,
        allocations=tuple(rows),
        proposed_candidate_ids=ids,
        approved_candidate_ids=approved_ids,
        deferred_candidate_ids=(),
        blocked_candidate_ids=(),
        campaign_cost_totals=tuple((p, 10.0 if p in PROBLEMS[:len(ids)] else 0.0) for p in PROBLEMS),
        campaign_duration_totals=tuple((p, 2 if p in PROBLEMS[:len(ids)] else 0) for p in PROBLEMS),
        total_proposed_cost=10.0 * len(ids),
        total_proposed_duration_days=2 * len(ids),
        budget_limit=1000.0,
        duration_limit_days=100,
        allocation_approval_recorded=approved,
        applied_resource_allocation=False,
        requires_human_review=not approved,
        proof_validity="NOT_VERIFIED",
        theorem_resolution="NOT_ASSESSED",
        claim_state_mutated=False,
    )
    return ResearchResourceAllocationPortfolio(**fields, portfolio_sha256=_digest(fields))


def build(source=None):
    return build_six_campaign_research_cycle(
        source or allocation(), cycle_id="cycle-230-test",
        created_at="2026-12-22T00:00:00Z",
    )


def test_cycle_covers_all_six_campaigns_in_canonical_order():
    cycle = build()
    assert tuple(row.campaign_id for row in cycle.campaign_cycles) == PROBLEMS
    assert cycle.campaign_count == 6
    assert validate_six_campaign_research_cycle(cycle)


def test_all_six_campaigns_ready_when_each_has_approved_candidate():
    cycle = build()
    assert cycle.cycle_status == "READY_FOR_SIX_CAMPAIGN_PREREGISTRATION"
    assert cycle.ready_campaign_ids == PROBLEMS
    assert cycle.blocked_campaign_ids == ()


def test_unapproved_allocation_blocks_all_campaigns():
    cycle = build(allocation(approved=False))
    assert cycle.cycle_status == "BLOCKED"
    assert cycle.blocked_campaign_ids == PROBLEMS
    assert all("ALLOCATION_APPROVAL_REQUIRED" in row.blockers
               for row in cycle.campaign_cycles)


def test_missing_campaign_candidate_produces_partial_readiness():
    cycle = build(allocation(include_all=False))
    assert cycle.cycle_status == "PARTIALLY_READY"
    assert cycle.ready_campaign_ids == ("riemann_hypothesis",)
    assert cycle.blocked_campaign_ids == PROBLEMS[1:]


def test_no_experiments_or_evidence_are_claimed_as_completed():
    cycle = build()
    assert cycle.experiment_execution_started is False
    assert cycle.evidence_verification_completed is False
    assert cycle.human_adjudication_completed is False


def test_each_campaign_has_explicit_remaining_cycle_stages():
    cycle = build()
    for row in cycle.campaign_cycles:
        assert row.pending_stages == CYCLE_STAGES[1:]


def test_unknown_approved_candidate_rejected():
    source = allocation()
    bad = replace(source, approved_candidate_ids=("UNKNOWN",))
    fields = {k: v for k, v in bad.__dict__.items() if k != "portfolio_sha256"}
    bad = replace(bad, portfolio_sha256=_digest(fields))
    with pytest.raises(ValueError):
        build(bad)


def test_tampered_campaign_record_detected():
    cycle = build()
    first = replace(cycle.campaign_cycles[0], campaign_status="BLOCKED")
    bad = replace(cycle, campaign_cycles=(first,) + cycle.campaign_cycles[1:])
    with pytest.raises(ValueError):
        validate_six_campaign_research_cycle(bad)


def test_proof_state_cannot_be_promoted():
    cycle = build()
    bad = replace(cycle, theorem_resolution="SOLVED")
    fields = {k: v for k, v in bad.__dict__.items() if k != "cycle_sha256"}
    bad = replace(bad, cycle_sha256=_digest(fields))
    with pytest.raises(ValueError):
        validate_six_campaign_research_cycle(bad)


def test_duplicate_cycle_campaign_rejected():
    cycle = build()
    bad = replace(cycle, campaign_cycles=(cycle.campaign_cycles[0],) * 6)
    fields = {k: v for k, v in bad.__dict__.items() if k != "cycle_sha256"}
    bad = replace(bad, cycle_sha256=_digest(fields))
    with pytest.raises(ValueError):
        validate_six_campaign_research_cycle(bad)
