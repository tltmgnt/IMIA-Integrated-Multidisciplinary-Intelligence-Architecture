import pytest
from imia.mathematical_competition import compete_conjectures,register_conjecture_competition
from imia.proof_registry import Claim,ProofRegistry

def candidate(relation):
    return {"candidates":[{"relation":relation}]}

def spec():
    return {"claim_id":"C28","variables":{"x":{"min":-2,"max":2},"y":{"min":-2,"max":2}},
      "assumptions":[
        {"coefficients":{"x":1,"y":1},"sense":">=","rhs":3},
        {"coefficients":{"x":1,"y":1},"sense":"<=","rhs":3}],
      "claim":{"coefficients":{"x":1},"sense":">=","rhs":2}}

def run():
    return compete_conjectures(
      [candidate({"coefficients":{"x":1,"y":1},"sense":"==","rhs":3}),
       candidate({"coefficients":{"x":1,"y":1},"sense":"==","rhs":99})],
      training_samples=[{"x":1,"y":2},{"x":2,"y":1}],
      validation_samples=[{"x":3,"y":0},{"x":4,"y":-1}],
      expanded_specifications=[spec()])

def test_competition_ranks_candidate_with_empirical_support():
    r=run()
    assert r["candidate_count"]==2
    assert r["candidates"][0]["disposition"]=="SURVIVED_BOUNDED_CHALLENGES"
    assert r["winner_candidate_id"]==r["candidates"][0]["candidate_id"]

def test_adversarial_validation_eliminates_false_candidate():
    r=run()
    eliminated=[x for x in r["candidates"] if x["disposition"]=="ELIMINATED_BY_COUNTEREXAMPLE"]
    assert eliminated
    assert eliminated[0]["validation_support"]==0

def test_all_candidates_retained_and_no_proof_claim():
    r=run()
    assert len(r["candidates"])==2
    assert r["governance"]["winner_is_proven"] is False
    assert r["governance"]["automatic_claim_promotion"] is False

def test_deterministic_competition_digest():
    assert run()==run()

def test_no_candidates_handled():
    r=compete_conjectures([],training_samples=[{"x":1}],validation_samples=[{"x":2}],
      expanded_specifications=[spec()])
    assert r["status"]=="NO_CANDIDATES"

def test_registry_roundtrip_preserves_competition_without_promotion():
    r=run()
    reg=ProofRegistry(claims=[Claim(id="C28",statement="candidate theorem")])
    saved=register_conjecture_competition(reg,evidence_id="comp-1",claim_id="C28",
      source={"training":[{"x":1,"y":2}],"specification":spec()},competition=r)
    restored=ProofRegistry.from_dict(saved.to_dict())
    assert len(restored.conjecture_competitions)==1
    assert restored.claims[0].status=="PROPOSED"

def test_registry_rejects_tampered_or_promoting_result():
    r=run()
    reg=ProofRegistry(claims=[Claim(id="C28",statement="candidate theorem")])
    bad=dict(r); bad["theorem_established"]=True
    with pytest.raises(ValueError):
      register_conjecture_competition(reg,evidence_id="bad",claim_id="C28",source={},competition=bad)
