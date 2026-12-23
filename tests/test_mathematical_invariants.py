import pytest
from imia.mathematical_invariants import (
    discover_affine_invariants,evaluate_invariants_on_samples,
    evaluate_invariants_on_expanded_domains,run_invariant_discovery,
    register_invariant_discovery)
from imia.proof_registry import Claim,ProofRegistry

def samples():
    return [{"x":1,"y":2},{"x":2,"y":1},{"x":3,"y":0},{"x":4,"y":-1}]

def test_discovers_shared_affine_pattern():
    r=discover_affine_invariants(samples(),coefficient_bound=2)
    assert r["candidate_count"]>0
    assert any(c["relation"]=={"coefficients":{"x":1,"y":1},"sense":"==","rhs":3} for c in r["candidates"])
    assert r["proof_of_invariant"] is False

def test_holdout_mismatch_detected():
    d=discover_affine_invariants(samples())
    v=evaluate_invariants_on_samples(d["candidates"],[{"x":5,"y":5}])
    assert any(x["status"]=="SAMPLE_VALIDATION_MISMATCH" for x in v["results"])

def test_invalid_sample_schema_rejected():
    with pytest.raises(ValueError): discover_affine_invariants([{"x":1},{"y":2}])

def test_expanded_domain_counterexample_checks_candidate():
    candidate={"relation":{"coefficients":{"x":1,"y":1},"sense":"==","rhs":3}}
    spec={"claim_id":"C27","variables":{"x":{"min":-2,"max":2},"y":{"min":-2,"max":2}},
      "assumptions":[{"coefficients":{"x":1},"sense":">=","rhs":-2}],
      "claim":{"coefficients":{"x":1},"sense":">=","rhs":2}}
    r=evaluate_invariants_on_expanded_domains([candidate],[spec])
    assert r["runs"][0]["counterexample"] is not None
    assert r["runs"][0]["invariant_checks"][0]["holds"] is False
    assert r["status"]=="EXPANDED_DOMAIN_MISMATCH"

def test_campaign_keeps_hypothesis_only_governance():
    spec={"claim_id":"C27","variables":{"x":{"min":-2,"max":2},"y":{"min":-2,"max":2}},
      "assumptions":[],"claim":{"coefficients":{"x":1},"sense":">=","rhs":2}}
    r=run_invariant_discovery(samples(),[{"x":5,"y":5}],[spec])
    assert r["hypothesis_only"] is True
    assert r["automatic_claim_promotion"] is False
    assert r["proof_of_invariant"] is False

def test_registry_roundtrip_no_claim_promotion():
    spec={"claim_id":"C27","variables":{"x":{"min":-2,"max":2},"y":{"min":-2,"max":2}},
      "assumptions":[],"claim":{"coefficients":{"x":1},"sense":">=","rhs":2}}
    source={"training":samples(),"validation":[{"x":5,"y":5}],"expanded":[spec]}
    d=run_invariant_discovery(samples(),source["validation"],[spec])
    reg=ProofRegistry(claims=[Claim(id="C27",statement="x >= 2")])
    saved=register_invariant_discovery(reg,evidence_id="inv-1",claim_id="C27",source=source,discovery=d)
    restored=ProofRegistry.from_dict(saved.to_dict())
    assert len(restored.invariant_discoveries)==1
    assert restored.claims[0].status=="PROPOSED"

def test_registry_rejects_tampered_discovery():
    spec={"claim_id":"C27","variables":{"x":{"min":-2,"max":2},"y":{"min":-2,"max":2}},
      "assumptions":[],"claim":{"coefficients":{"x":1},"sense":">=","rhs":2}}
    d=run_invariant_discovery(samples(),[{"x":5,"y":5}],[spec])
    d["proof_of_invariant"]=True
    with pytest.raises(ValueError): register_invariant_discovery(
      ProofRegistry(claims=[Claim(id="C27",statement="x>=2")]),
      evidence_id="inv-2",claim_id="C27",source={"samples":samples()},discovery=d)
