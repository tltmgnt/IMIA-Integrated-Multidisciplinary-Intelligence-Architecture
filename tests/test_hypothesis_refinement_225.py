"""Synthetic tests for Milestone 225."""
import pytest
from imia.cross_problem_discovery_intelligence_221 import ResearchHypothesis, DiscoveryPortfolio, _digest as d_digest
from imia.independent_hypothesis_challenge_224 import ChallengeAssessment, IndependentChallengePortfolio, _digest as c_digest
from imia.hypothesis_refinement_225 import (
    HypothesisRefinementSubmission, build_hypothesis_refinement_portfolio,
    validate_hypothesis_refinement_portfolio,
)

def _inputs(outcome="COUNTEREXAMPLE_FOUND"):
    h=ResearchHypothesis(
        hypothesis_id="H225-1",target_problem_id="riemann_hypothesis",origin_kind="EVIDENCE_GAP",
        transfer_id="",experiment_id="",gap_id="gap",hypothesis_type="EVIDENCE_BRIDGE",
        statement="Original candidate.",rationale="Synthetic fixture.",assumptions=("A1",),
        supporting_evidence_refs=("seed",),contradicting_evidence_refs=(),counterexample_refs=(),
        temporal_phase="T0",topological_relation="gap",next_experiment_proposal="test",
        confidence_heuristic=1,confidence_semantics="heuristic prioritization only; not probability")
    df=dict(hypotheses=(h,),state_counts=(("PROPOSED",1),),problem_counts=(("riemann_hypothesis",1),),
        origin_counts=(("EVIDENCE_GAP",1),),covered_problem_ids=("riemann_hypothesis",),
        uncovered_problem_ids=(),evidence_gap_count=1,counterexample_link_count=0,
        proof_validity="NOT_VERIFIED",theorem_resolution="NOT_ASSESSED",claim_state_mutated=False)
    discovery=DiscoveryPortfolio(**df,portfolio_sha256=d_digest(df))
    a=ChallengeAssessment(h.hypothesis_id,h.target_problem_id,outcome,True,(),(),"reviewer",
        ("challenge-log",),("counter-1",) if outcome=="COUNTEREXAMPLE_FOUND" else (),
        ("assumption-fail-1",) if outcome=="ASSUMPTION_FAILURE" else (),"Recorded challenge.")
    cf=dict(source_discovery_sha256=discovery.portfolio_sha256,source_quality_sha256="a"*64,
        assessments=(a,),eligible_hypothesis_ids=(h.hypothesis_id,),challenged_hypothesis_ids=(h.hypothesis_id,),
        blocked_hypothesis_ids=(),missing_challenge_ids=(),outcome_counts=((outcome,1),),
        proof_validity="NOT_VERIFIED",theorem_resolution="NOT_ASSESSED",claim_state_mutated=False)
    challenge=IndependentChallengePortfolio(**cf,portfolio_sha256=c_digest(cf))
    return discovery,challenge,h.hypothesis_id

def _submission(hid,**changes):
    x=dict(hypothesis_id=hid,decision="REVISE",revised_statement="Revised candidate under restricted domain.",
        revised_scope="Restrict to domain D and exclude counterexample case.",
        revised_assumptions=("A1 revised",),retained_counterexample_refs=("counter-1",),
        resolved_failure_refs=(),refinement_rationale="Narrow scope after counterexample.",
        next_discriminating_test="Test boundary family B.",researcher_ref="researcher-1",
        evidence_refs=("revision-note-1",))
    x.update(changes)
    return HypothesisRefinementSubmission(**x)

def test_counterexample_is_retained_and_revision_pending_rechallenge():
    d,c,hid=_inputs()
    p=build_hypothesis_refinement_portfolio(d,c,(_submission(hid),))
    assert p.assessments[0].status=="REVISED_PENDING_RECHALLENGE"
    assert p.assessments[0].retained_counterexample_refs==("counter-1",)
    assert p.proof_validity=="NOT_VERIFIED" and validate_hypothesis_refinement_portfolio(p)

def test_counterexample_cannot_be_silently_dropped():
    d,c,hid=_inputs()
    p=build_hypothesis_refinement_portfolio(d,c,(_submission(hid,retained_counterexample_refs=()),))
    assert p.assessments[0].status=="BLOCKED"
    assert "COUNTEREXAMPLE_NOT_RETAINED" in p.assessments[0].blockers

def test_assumption_failure_must_be_addressed():
    d,c,hid=_inputs("ASSUMPTION_FAILURE")
    p=build_hypothesis_refinement_portfolio(d,c,(_submission(hid,retained_counterexample_refs=(),
        resolved_failure_refs=()),))
    assert "ASSUMPTION_FAILURE_NOT_ADDRESSED" in p.assessments[0].blockers

def test_missing_required_refinement_is_reported():
    d,c,hid=_inputs()
    p=build_hypothesis_refinement_portfolio(d,c,())
    assert p.missing_refinement_ids==(hid,)

def test_duplicate_submission_rejected():
    d,c,hid=_inputs()
    with pytest.raises(ValueError):
        build_hypothesis_refinement_portfolio(d,c,(_submission(hid),_submission(hid)))

def test_unknown_hypothesis_rejected():
    d,c,_=_inputs()
    with pytest.raises(ValueError):
        build_hypothesis_refinement_portfolio(d,c,(_submission("unknown"),))

def test_blocked_challenge_cannot_be_retested_before_clearance():
    d,c,hid=_inputs("BLOCKED")
    p=build_hypothesis_refinement_portfolio(d,c,(_submission(hid,decision="RETEST",
        retained_counterexample_refs=(),resolved_failure_refs=()),))
    assert p.assessments[0].status=="BLOCKED"
    assert "UPSTREAM_CHALLENGE_BLOCKER_MUST_BE_CLEARED_FIRST" in p.assessments[0].blockers

def test_withdrawal_preserves_reason():
    d,c,hid=_inputs()
    p=build_hypothesis_refinement_portfolio(d,c,(_submission(hid,decision="WITHDRAW",
        retained_counterexample_refs=()),))
    assert p.withdrawn_ids==(hid,)

def test_retest_requires_evidence():
    with pytest.raises(ValueError):
        _submission("H",decision="RETEST",evidence_refs=()).validate()

def test_proof_state_cannot_be_promoted():
    d,c,hid=_inputs()
    p=build_hypothesis_refinement_portfolio(d,c,(_submission(hid),))
    from dataclasses import replace
    with pytest.raises(ValueError):
        validate_hypothesis_refinement_portfolio(replace(p,proof_validity="VERIFIED"))

def test_digest_tampering_detected():
    d,c,hid=_inputs()
    p=build_hypothesis_refinement_portfolio(d,c,(_submission(hid),))
    from dataclasses import replace
    with pytest.raises(ValueError):
        validate_hypothesis_refinement_portfolio(replace(p,portfolio_sha256="0"*64))
