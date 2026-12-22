import pytest
from imia.mathematical_minimization import (
    minimize_counterexample, reduce_counterexample_assumptions, refine_conjecture_from_counterexample,
    register_counterexample_minimization, register_conjecture_refinement)
from imia.proof_registry import Claim, ProofRegistry

def spec():
    return {"claim_id":"C-M26","variables":{"x":{"min":-4,"max":4},"y":{"min":-2,"max":2}},
      "assumptions":[{"coefficients":{"x":1},"sense":">=","rhs":-4},
                     {"coefficients":{"y":1},"sense":">=","rhs":-2}],
      "claim":{"coefficients":{"x":1},"sense":">=","rhs":2}}
def witness(): return {"assignment":{"x":-4,"y":0}}

def test_minimization_is_deterministic_and_finds_domain_minimum():
    a=minimize_counterexample(spec(),witness())
    assert a == minimize_counterexample(spec(),witness())
    assert a["assignment"] == {"x":-4,"y":-2}
    assert a["minimality_established"] is True

def test_budget_exhaustion_not_reported_as_minimal():
    r=minimize_counterexample(spec(),witness(),max_states=1)
    assert r["status"] == "MINIMIZATION_INCOMPLETE" and not r["minimality_established"]

def test_greedy_assumption_reduction():
    r=reduce_counterexample_assumptions(spec(),witness())
    assert r["status"] == "ASSUMPTION_SUBSET_MINIMIZED"
    assert r["retained_assumptions"] == []
    assert "greedy" in r["minimality"]

def test_refinement_generates_and_tests_all_linear_branches():
    r=refine_conjecture_from_counterexample(spec(),witness())
    assert len(r["branch_results"]) == 4
    assert r["refinement_disposition"] == "HYPOTHESIS_ONLY"
    assert r["automatic_claim_promotion"] is False

def test_invalid_witness_rejected():
    with pytest.raises(ValueError): minimize_counterexample(spec(),{"assignment":{"x":0,"y":0}})

def test_registry_roundtrip_preserves_evidence_without_promotion():
    s=spec(); m=minimize_counterexample(s,witness()); a=reduce_counterexample_assumptions(s,witness())
    reg=ProofRegistry(claims=[Claim(id="C-M26",statement="x >= 2")])
    saved=register_counterexample_minimization(reg,evidence_id="min-1",specification=s,minimization=m,assumption_reduction=a)
    restored=ProofRegistry.from_dict(saved.to_dict())
    assert len(restored.counterexample_minimizations)==1 and restored.claims[0].status=="PROPOSED"

def test_refinement_digest_tampering_rejected():
    r=refine_conjecture_from_counterexample(spec(),witness())
    reg=ProofRegistry(claims=[Claim(id="C-M26",statement="x >= 2")])
    saved=register_conjecture_refinement(reg,evidence_id="ref-1",refinement=r)
    assert saved.claims[0].status=="PROPOSED"
    changed=dict(r); changed["status"]="REFINEMENT_SURVIVES_BOUNDED_SEARCH"
    with pytest.raises(ValueError,match="digest mismatch"):
        register_conjecture_refinement(reg,evidence_id="ref-2",refinement=changed)

def test_refinement_cannot_promote_claim():
    r=refine_conjecture_from_counterexample(spec(),witness()); r["automatic_claim_promotion"]=True
    with pytest.raises(ValueError):
        register_conjecture_refinement(ProofRegistry(),evidence_id="bad",refinement=r)
