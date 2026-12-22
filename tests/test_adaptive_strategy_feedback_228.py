"""Synthetic tests for IMIA milestone 228."""
from dataclasses import replace
import pytest

from imia.research_strategy_synthesis_227 import (
    ExperimentStrategyCandidate, ResearchStrategyPortfolio, StrategyAssessment, _digest,
)
from imia.adaptive_strategy_feedback_228 import (
    StrategyObservation, build_adaptive_strategy_feedback,
    validate_adaptive_strategy_feedback,
)


def strategy():
    a = StrategyAssessment("C1", "H1", "riemann_hypothesis", 70.0, True,
        "SELECTED_FOR_HUMAN_REVIEW", 10.0, 2, (), (), "fixture")
    fields = dict(source_benchmark_sha256="a"*64, source_convergence_sha256="b"*64,
        assessments=(a,), selected_candidate_ids=("C1",), deferred_candidate_ids=(),
        blocked_candidate_ids=(), campaign_coverage=(("riemann_hypothesis", 1),),
        total_selected_cost=10.0, total_selected_duration_days=2, budget_limit=20.0,
        duration_limit_days=5, objective="fixture", proof_validity="NOT_VERIFIED",
        theorem_resolution="NOT_ASSESSED", claim_state_mutated=False)
    return ResearchStrategyPortfolio(**fields, portfolio_sha256=_digest(fields))


def obs(state="VERIFIED", outcome="IMPROVED", **kw):
    fields = dict(observation_id="O1", candidate_id="C1", outcome=outcome,
        evidence_state=state, expected_information_gain=10.0,
        actual_information_gain=15.0, actual_cost=12.0, actual_duration_days=3,
        evidence_refs=("evidence-1",) if state == "VERIFIED" else (),
        counterexample_refs=("ce-1",) if outcome == "COUNTEREXAMPLE_FOUND" else (),
        reproduction_ref="", researcher_feedback="reviewed", recorded_at="2026-12-22T00:00:00Z")
    fields.update(kw)
    return StrategyObservation(**fields)


def test_verified_high_yield_proposes_bounded_increase():
    p = build_adaptive_strategy_feedback(strategy(), (obs(),))
    assert p.feedback[0].proposed_priority_delta == 10.0
    assert p.feedback[0].applied_priority_delta == 0.0


def test_unverified_observation_does_not_change_priority():
    p = build_adaptive_strategy_feedback(strategy(), (obs(state="UNVERIFIED"),))
    assert p.feedback[0].proposed_priority_delta == 0.0
    assert p.unverified_observation_count == 1


def test_human_approval_applies_proposed_adjustment():
    p = build_adaptive_strategy_feedback(strategy(), (obs(),), human_approval=True)
    assert p.feedback[0].applied_priority_delta == 10.0
    assert validate_adaptive_strategy_feedback(p)


def test_verified_counterexample_reduces_priority():
    p = build_adaptive_strategy_feedback(strategy(), (obs(outcome="COUNTEREXAMPLE_FOUND"),))
    assert p.feedback[0].proposed_priority_delta == -10.0


def test_verified_observation_requires_evidence_refs():
    with pytest.raises(ValueError):
        build_adaptive_strategy_feedback(strategy(), (obs(evidence_refs=()),))


def test_counterexample_requires_reference():
    with pytest.raises(ValueError):
        build_adaptive_strategy_feedback(strategy(), (obs(outcome="COUNTEREXAMPLE_FOUND", counterexample_refs=()),))


def test_duplicate_observation_rejected():
    with pytest.raises(ValueError):
        build_adaptive_strategy_feedback(strategy(), (obs(), obs()))


def test_unknown_candidate_rejected():
    with pytest.raises(ValueError):
        build_adaptive_strategy_feedback(strategy(), (obs(candidate_id="UNKNOWN"),))


def test_priority_delta_bound_enforced():
    with pytest.raises(ValueError):
        build_adaptive_strategy_feedback(strategy(), (obs(),), max_priority_delta=11)


def test_digest_tampering_detected():
    p = build_adaptive_strategy_feedback(strategy(), (obs(),))
    with pytest.raises(ValueError):
        validate_adaptive_strategy_feedback(replace(p, portfolio_sha256="f"*64))


def test_proof_state_cannot_be_promoted():
    p = build_adaptive_strategy_feedback(strategy(), (obs(),))
    with pytest.raises(ValueError):
        validate_adaptive_strategy_feedback(replace(p, proof_validity="VERIFIED"))


def test_no_observations_produces_no_reallocation():
    p = build_adaptive_strategy_feedback(strategy(), ())
    assert p.applied_priority_deltas == ()
    assert p.requires_human_review is False
