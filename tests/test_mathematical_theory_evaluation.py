import pytest
from imia.mathematical_theory import synthesize_candidate_theories
from imia.mathematical_theory_evaluation import (
    evaluate_theory_predictions, generate_discriminating_cases)
from imia.mathematical_competition import _digest

def synthesis():
    candidates = [
        {"candidate_id":"a","relation":{"coefficients":{"x":1},"sense":"==","rhs":2},"disposition":"SURVIVED_BOUNDED_CHALLENGES"},
        {"candidate_id":"b","relation":{"coefficients":{"x":1},"sense":"==","rhs":3},"disposition":"SURVIVED_BOUNDED_CHALLENGES"}]
    artifact={"schema":"imia.conjecture-competition/1.0","candidates":candidates}
    artifact["competition_sha256"]=_digest(artifact)
    return synthesize_candidate_theories(artifact)

def test_evaluation_detects_observation_mismatch():
    result=evaluate_theory_predictions(synthesis(),observations=[
        {"observation_id":"o1","assignment":{"x":2},"observed":{"a":False}}])
    assert result["evaluations"][0]["mismatch_count"] == 1
    assert result["evaluations"][0]["status"] == "OBSERVATIONAL_MISMATCH"

def test_agreement_is_not_proof():
    result=evaluate_theory_predictions(synthesis(),observations=[
        {"assignment":{"x":2},"observed":{"a":True}}])
    assert result["governance"]["observations_are_proof"] is False
    assert result["governance"]["automatic_claim_promotion"] is False

def test_revision_is_proposal_only():
    s=synthesis()
    tid=s["theories"][0]["theory_id"]
    result=evaluate_theory_predictions(s,observations=[],
        revision_candidates=[{"theory_id":tid,"revision_id":"r1","relations":[],"rationale":"test"}])
    assert result["evaluations"][0]["revision_proposals"][0]["status"] == "PROPOSED_REVISION_ONLY"

def test_discriminating_assignment_identifies_disagreement():
    s=synthesis()
    result=generate_discriminating_cases(s["theories"],[{"x":2},{"x":9}])
    assert result["discriminating_case_count"] == 1

def test_synthesis_digest_tampering_rejected():
    s=synthesis(); s["theories"][0]["theory_id"]="tampered"
    with pytest.raises(ValueError):
        evaluate_theory_predictions(s,observations=[])

def test_missing_variables_rejected():
    s=synthesis()
    with pytest.raises(ValueError):
        evaluate_theory_predictions(s,observations=[{"assignment":{},"observed":{"a":True}}])
