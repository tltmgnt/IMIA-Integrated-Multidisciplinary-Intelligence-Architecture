"""Synthetic tests for Milestone 224 independent hypothesis challenge."""
import pytest

from imia.cross_problem_discovery_intelligence_221 import ResearchHypothesis, DiscoveryPortfolio, _digest as discovery_digest
from imia.discovery_quality_assurance_222 import HypothesisReview, DiscoveryQualityPortfolio, evaluate_discovery_portfolio
from imia.independent_hypothesis_challenge_224 import (
    HypothesisChallengeDossier, build_independent_challenge_portfolio,
    validate_independent_challenge_portfolio,
)

def _inputs():
    h = ResearchHypothesis(
        hypothesis_id="H224-1", target_problem_id="riemann_hypothesis",
        origin_kind="EVIDENCE_GAP", transfer_id="", experiment_id="", gap_id="gap-1",
        hypothesis_type="EVIDENCE_BRIDGE", statement="Test a precisely stated intermediate claim.",
        rationale="Synthetic fixture only.", assumptions=("A is assumed.",),
        supporting_evidence_refs=("ev-seed",), contradicting_evidence_refs=(),
        counterexample_refs=(), temporal_phase="INITIAL", topological_relation="unconnected-gap",
        next_experiment_proposal="Search a bounded family for a counterexample.",
        confidence_heuristic=1, confidence_semantics="heuristic prioritization only; not probability",
    )
    fields = dict(hypotheses=(h,), state_counts=(("PROPOSED",1),),
        problem_counts=(("riemann_hypothesis",1),), origin_counts=(("EVIDENCE_GAP",1),),
        covered_problem_ids=("riemann_hypothesis",), uncovered_problem_ids=(),
        evidence_gap_count=1, counterexample_link_count=0,
        proof_validity="NOT_VERIFIED", theorem_resolution="NOT_ASSESSED", claim_state_mutated=False)
    discovery = DiscoveryPortfolio(**fields, portfolio_sha256=discovery_digest(fields))
    review = HypothesisReview(
        hypothesis_id=h.hypothesis_id, source_portfolio_sha256=discovery.portfolio_sha256,
        reviewer_ref="reviewer-A", review_rationale="Synthetic review.",
        novelty_status="DISTINCT_CANDIDATE", prior_artifact_refs=("prior-1",),
        comparison_method="Compare definitions and stated scope.", mathematical_coherence=4,
        falsifiable=True, falsifiable_prediction="A bounded test will distinguish cases.",
        counterexample_search_protocol="Enumerate the declared bounded family.",
        causal_status="NOT_APPLICABLE", causal_evidence_refs=(),
        temporal_phase="INITIAL", previous_phase="PREVIOUS", parent_review_digest="",
        decision="ACCEPT_FOR_TEST",
    )
    quality = evaluate_discovery_portfolio(discovery, (review,))
    return discovery, quality, h.hypothesis_id

def _dossier(hid, **changes):
    values = dict(
        hypothesis_id=hid, formal_statement="For all x in domain D, property P(x) holds.",
        definitions_and_domain="D is the positive integers; P is explicitly defined.",
        assumptions=("A1: stated domain restriction.",), prior_result_refs=("prior-1",),
        adversarial_construction_refs=("adversarial-1",), boundary_case_refs=("boundary-1",),
        challenge_protocol="Attempt counterexample search over declared boundary and adversarial cases.",
        independent_reviewer_ref="independent-reviewer-2",
        independence_attestation_ref="attestation-2", outcome="SURVIVES_CHALLENGE",
        evidence_refs=("challenge-log-1",), counterexample_refs=(),
        assumption_failure_refs=(), blocker_notes=(),
    )
    values.update(changes)
    return HypothesisChallengeDossier(**values)

def test_surviving_challenge_is_not_proof():
    discovery, quality, hid = _inputs()
    report = build_independent_challenge_portfolio(discovery, quality, (_dossier(hid),))
    assert report.assessments[0].outcome == "SURVIVES_CHALLENGE"
    assert report.proof_validity == "NOT_VERIFIED"
    assert report.theorem_resolution == "NOT_ASSESSED"
    assert report.claim_state_mutated is False
    assert validate_independent_challenge_portfolio(report)

def test_missing_adversarial_material_blocks_and_creates_remediation():
    discovery, quality, hid = _inputs()
    report = build_independent_challenge_portfolio(
        discovery, quality, (_dossier(hid, adversarial_construction_refs=()),))
    assert report.assessments[0].outcome == "BLOCKED"
    assert "MISSING:adversarial_construction_refs" in report.assessments[0].blockers
    assert report.assessments[0].remediation_tasks

def test_counterexample_requires_reference():
    with pytest.raises(ValueError):
        _dossier("H", outcome="COUNTEREXAMPLE_FOUND", counterexample_refs=()).validate()

def test_assumption_failure_requires_reference():
    with pytest.raises(ValueError):
        _dossier("H", outcome="ASSUMPTION_FAILURE", assumption_failure_refs=()).validate()

def test_only_accepted_hypothesis_can_be_challenged():
    discovery, quality, hid = _inputs()
    with pytest.raises(ValueError):
        build_independent_challenge_portfolio(discovery, quality, (_dossier("unknown"),))

def test_duplicate_dossier_rejected():
    discovery, quality, hid = _inputs()
    with pytest.raises(ValueError):
        build_independent_challenge_portfolio(discovery, quality, (_dossier(hid), _dossier(hid)))

def test_missing_dossier_is_reported():
    discovery, quality, _ = _inputs()
    report = build_independent_challenge_portfolio(discovery, quality, ())
    assert report.missing_challenge_ids == ("H224-1",)

def test_quality_portfolio_must_match_discovery():
    discovery, quality, hid = _inputs()
    bad = DiscoveryPortfolio(**{**discovery.__dict__, "portfolio_sha256":"0"*64})
    with pytest.raises(ValueError):
        build_independent_challenge_portfolio(bad, quality, ())

def test_counterexample_is_preserved():
    discovery, quality, hid = _inputs()
    dossier = _dossier(hid, outcome="COUNTEREXAMPLE_FOUND",
        counterexample_refs=("counter-1",), evidence_refs=("challenge-log-2",))
    report = build_independent_challenge_portfolio(discovery, quality, (dossier,))
    assert report.assessments[0].outcome == "COUNTEREXAMPLE_FOUND"
    assert report.assessments[0].counterexample_refs == ("counter-1",)

def test_explicit_blocked_outcome_retains_reason():
    discovery, quality, hid = _inputs()
    report = build_independent_challenge_portfolio(
        discovery, quality, (_dossier(hid, outcome="BLOCKED", blocker_notes=("review conflict",)),))
    assert report.assessments[0].outcome == "BLOCKED"
    assert report.assessments[0].blockers == ("review conflict",)

def test_digest_tampering_detected():
    discovery, quality, hid = _inputs()
    report = build_independent_challenge_portfolio(discovery, quality, (_dossier(hid),))
    bad = DiscoveryQualityPortfolio(**{**quality.__dict__, "portfolio_sha256":"f"*64})
    with pytest.raises(ValueError):
        build_independent_challenge_portfolio(discovery, bad, ())
    assert validate_independent_challenge_portfolio(report)
