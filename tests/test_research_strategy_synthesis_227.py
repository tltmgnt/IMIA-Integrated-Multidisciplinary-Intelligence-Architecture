"""Synthetic tests for IMIA milestone 227."""
from dataclasses import replace
import pytest
from imia.iterative_hypothesis_rechallenge_226 import RechallengeConvergencePortfolio, _digest as digest
from imia.six_campaign_discovery_benchmark_223 import CampaignDiscoveryMetrics, SixCampaignDiscoveryBenchmark
from imia.research_strategy_synthesis_227 import (
    ExperimentStrategyCandidate, build_research_strategy_portfolio,
    validate_research_strategy_portfolio,
)


def sources():
    metric=CampaignDiscoveryMetrics("riemann_hypothesis", True, 1, 1, 0, 1, 0, 0,
        1, 0, 0, 1, 0, 100.0, 100.0, 100.0, 100.0, "REVIEWED")
    bfields=dict(campaign_metrics=(metric,), campaign_count=1, dossier_count=1,
        campaigns_with_dossiers=1,total_hypotheses=1,total_reviewed=1,total_pending=0,
        total_accepted_for_test=0,overall_review_coverage_percent=0.0,
        overall_novelty_resolution_percent=0.0,overall_falsifiability_percent=0.0,
        complete_campaign_coverage=False,
        benchmark_interpretation="Synthetic fixture only.",proof_validity="NOT_VERIFIED",
        theorem_resolution="NOT_ASSESSED",claim_state_mutated=False)
    b=SixCampaignDiscoveryBenchmark(**bfields,benchmark_sha256=digest(bfields))
    cfields=dict(source_refinement_sha256="a"*64,assessments=tuple(),
        missing_rechallenge_ids=tuple(),active_lineage_ids=tuple(),
        stabilized_for_review_ids=("H1",),withdrawn_ids=tuple(),deferred_ids=tuple(),
        non_progress_ids=tuple(),budget_limited_ids=tuple(),proof_validity="NOT_VERIFIED",
        theorem_resolution="NOT_ASSESSED",claim_state_mutated=False)
    c=RechallengeConvergencePortfolio(**cfields,portfolio_sha256=digest(cfields))
    return b,c


def candidate(cid="C1", **kw):
    v=dict(candidate_id=cid,hypothesis_id="H1",problem_id="riemann_hypothesis",
        research_question="Test boundary behavior.",protocol_ref="protocol-1",
        evidence_gap_refs=("gap-1",),prerequisite_refs=(),estimated_cost=100,
        estimated_duration_days=5,expected_information_gain=90,feasibility=80,
        risk=20,cross_problem_reuse=70,human_priority=80)
    v.update(kw)
    return ExperimentStrategyCandidate(**v)


def build(rows, budget=1000, days=30):
    b,c=sources()
    return build_research_strategy_portfolio(b,c,rows,budget_limit=budget,duration_limit_days=days)


def test_selects_feasible_candidate():
    p=build((candidate(),))
    assert p.selected_candidate_ids==("C1",)
    assert validate_research_strategy_portfolio(p)


def test_budget_defers_candidate():
    p=build((candidate(),),budget=50)
    assert p.deferred_candidate_ids==("C1",)


def test_duration_defers_candidate():
    p=build((candidate(),),days=2)
    assert p.deferred_candidate_ids==("C1",)


def test_unstabilized_hypothesis_is_blocked():
    b,c=sources()
    c=replace(c,stabilized_for_review_ids=(),portfolio_sha256="")
    fields={k:v for k,v in c.__dict__.items() if k!="portfolio_sha256"}
    c=replace(c,portfolio_sha256=digest(fields))
    p=build_research_strategy_portfolio(b,c,(candidate(),),budget_limit=1000,duration_limit_days=30)
    assert p.blocked_candidate_ids==("C1",)


def test_missing_gap_blocks_candidate():
    p=build((candidate(evidence_gap_refs=()),))
    assert p.blocked_candidate_ids==("C1",)


def test_duplicate_ids_rejected():
    with pytest.raises(ValueError):
        build((candidate(),candidate()))


def test_invalid_campaign_rejected():
    with pytest.raises(ValueError):
        build((candidate(problem_id="not_a_campaign"),))


def test_prerequisite_not_selected_defers():
    p=build((candidate(prerequisite_refs=("MISSING",)),))
    assert p.deferred_candidate_ids==("C1",)


def test_candidate_capacity_enforced():
    b,c=sources()
    rows=tuple(candidate(f"C{i}") for i in range(3))
    p=build_research_strategy_portfolio(b,c,rows,budget_limit=1000,duration_limit_days=30,max_candidates=1)
    assert len(p.selected_candidate_ids)==1


def test_digest_tampering_detected():
    p=build((candidate(),))
    with pytest.raises(ValueError):
        validate_research_strategy_portfolio(replace(p,portfolio_sha256="f"*64))


def test_proof_state_cannot_be_promoted():
    p=build((candidate(),))
    with pytest.raises(ValueError):
        validate_research_strategy_portfolio(replace(p,proof_validity="VERIFIED"))
