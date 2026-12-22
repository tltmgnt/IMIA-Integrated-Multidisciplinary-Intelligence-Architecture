"""Synthetic tests for IMIA milestone 229."""
from dataclasses import replace
import pytest

from imia.research_strategy_synthesis_227 import ResearchStrategyPortfolio, StrategyAssessment, _digest
from imia.adaptive_strategy_feedback_228 import AdaptiveStrategyFeedbackPortfolio, CandidateFeedback
from imia.verified_learning_resource_allocation_229 import (
    IndependentLearningAttestation, build_research_resource_allocation,
    validate_research_resource_allocation,
)


def fixtures():
    assessments = (
        StrategyAssessment("C1", "H1", "riemann_hypothesis", 80.0, True,
            "SELECTED_FOR_HUMAN_REVIEW", 100.0, 4, (), (), "fixture"),
        StrategyAssessment("C2", "H2", "p_vs_np", 70.0, True,
            "SELECTED_FOR_HUMAN_REVIEW", 80.0, 3, (), (), "fixture"),
    )
    sf = dict(source_benchmark_sha256="a"*64, source_convergence_sha256="b"*64,
        assessments=assessments, selected_candidate_ids=("C1","C2"),
        deferred_candidate_ids=(), blocked_candidate_ids=(),
        campaign_coverage=(("riemann_hypothesis",1),("p_vs_np",1)),
        total_selected_cost=180.0, total_selected_duration_days=7,
        budget_limit=200.0, duration_limit_days=10, objective="fixture",
        proof_validity="NOT_VERIFIED", theorem_resolution="NOT_ASSESSED",
        claim_state_mutated=False)
    strategy = ResearchStrategyPortfolio(**sf, portfolio_sha256=_digest(sf))
    fb = (
        CandidateFeedback("C1", ("O1",), 1, 0, 0, 0, 1.5, 10.0, 10.0,
            "VERIFIED_HIGH_YIELD", "fixture"),
        CandidateFeedback("C2", ("O2",), 1, 0, 0, 0, 0.2, -5.0, -5.0,
            "VERIFIED_LOW_YIELD", "fixture"),
    )
    ff = dict(source_strategy_sha256=strategy.portfolio_sha256,
        observations_sha256="c"*64, feedback=fb,
        proposed_reallocation_order=("C1","C2"), human_approval_recorded=True,
        applied_priority_deltas=(("C1",10.0),("C2",-5.0)),
        verified_observation_count=2, unverified_observation_count=0,
        rejected_observation_count=0, missing_observation_count=0,
        requires_human_review=False, proof_validity="NOT_VERIFIED",
        theorem_resolution="NOT_ASSESSED", claim_state_mutated=False)
    feedback = AdaptiveStrategyFeedbackPortfolio(**ff, portfolio_sha256=_digest(ff))
    a1 = IndependentLearningAttestation("C1","E1","IMPROVED","ev1","rep1","rev1","ind1",("O1",),())
    a2 = IndependentLearningAttestation("C2","E2","NO_IMPROVEMENT","ev2","rep2","rev2","ind2",("O2",),())
    return strategy, feedback, (a1,a2)


def build(**kw):
    s,f,a = fixtures()
    args = dict(budget_limit=200.0, duration_limit_days=10)
    args.update(kw)
    return build_research_resource_allocation(s,f,a,**args)


def test_proposes_all_eligible_candidates():
    p = build()
    assert set(p.proposed_candidate_ids) == {"C1","C2"}
    assert validate_research_resource_allocation(p)


def test_allocation_is_not_applied_automatically():
    p = build()
    assert p.applied_resource_allocation is False
    assert p.approved_candidate_ids == ()


def test_explicit_approval_records_approved_candidates():
    p = build(allocation_approval=True)
    assert set(p.approved_candidate_ids) == set(p.proposed_candidate_ids)
    assert validate_research_resource_allocation(p)


def test_unreproduced_positive_adjustment_is_ignored():
    s,f,a = fixtures()
    p = build_research_resource_allocation(s,f,(a[1],),budget_limit=200,duration_limit_days=10)
    row = next(x for x in p.allocations if x.candidate_id == "C1")
    assert row.reproduced_priority_adjustment == 0.0


def test_reproduced_adverse_outcome_allows_negative_adjustment():
    p = build()
    row = next(x for x in p.allocations if x.candidate_id == "C2")
    assert row.reproduced_priority_adjustment == -5.0


def test_campaign_budget_cap_applies():
    p = build(campaign_budget_limits=(("riemann_hypothesis",50.0),))
    assert "C1" in p.deferred_candidate_ids


def test_global_budget_cap_applies():
    p = build(budget_limit=90.0)
    assert len(p.proposed_candidate_ids) == 1


def test_global_duration_cap_applies():
    p = build(duration_limit_days=3)
    assert len(p.proposed_candidate_ids) == 1


def test_campaign_duration_cap_applies():
    p = build(campaign_duration_limits=(("riemann_hypothesis",2),))
    assert "C1" in p.deferred_candidate_ids


def test_duplicate_attestation_rejected():
    s,f,a = fixtures()
    with pytest.raises(ValueError):
        build_research_resource_allocation(s,f,(a[0],a[0]),budget_limit=200,duration_limit_days=10)


def test_counterexample_requires_reference():
    s,f,a = fixtures()
    bad = replace(a[0], outcome="COUNTEREXAMPLE_FOUND", counterexample_refs=())
    with pytest.raises(ValueError):
        build_research_resource_allocation(s,f,(bad,a[1]),budget_limit=200,duration_limit_days=10)


def test_feedback_strategy_link_mismatch_rejected():
    s,f,a = fixtures()
    bad = replace(f, source_strategy_sha256="f"*64)
    with pytest.raises(ValueError):
        build_research_resource_allocation(s,bad,a,budget_limit=200,duration_limit_days=10)


def test_proof_state_cannot_be_promoted():
    p = build()
    with pytest.raises(ValueError):
        validate_research_resource_allocation(replace(p, proof_validity="VERIFIED"))


def test_digest_tampering_detected():
    p = build()
    with pytest.raises(ValueError):
        validate_research_resource_allocation(replace(p, portfolio_sha256="f"*64))

def test_attestation_must_bind_to_feedback_observation():
    s,f,a = fixtures()
    bad = replace(a[0], source_observation_ids=("UNRELATED",))
    with pytest.raises(ValueError):
        build_research_resource_allocation(s,f,(bad,a[1]),budget_limit=200,duration_limit_days=10)


def test_non_finite_budget_rejected():
    with pytest.raises(ValueError):
        build(budget_limit=float("nan"))
