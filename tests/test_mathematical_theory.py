import pytest
from imia.mathematical_theory import synthesize_candidate_theories,register_theory_synthesis
from imia.mathematical_competition import _digest
from imia.proof_registry import Claim,ProofRegistry

def competition():
    candidates=[
      {"candidate_id":"a","relation":{"coefficients":{"x":1,"y":1},"sense":"==","rhs":3},"disposition":"SURVIVED_BOUNDED_CHALLENGES"},
      {"candidate_id":"b","relation":{"coefficients":{"y":1,"z":1},"sense":"==","rhs":5},"disposition":"SURVIVED_BOUNDED_CHALLENGES"},
      {"candidate_id":"c","relation":{"coefficients":{"w":1},"sense":"==","rhs":2},"disposition":"SURVIVED_BOUNDED_CHALLENGES"},
      {"candidate_id":"d","relation":{"coefficients":{"x":1},"sense":"==","rhs":99},"disposition":"ELIMINATED_BY_COUNTEREXAMPLE"}]
    obj={"schema":"imia.conjecture-competition/1.0","candidates":candidates}
    obj["competition_sha256"]=_digest(obj)
    return obj

def test_groups_related_conjectures_by_shared_variables():
    r=synthesize_candidate_theories(competition())
    assert r["theory_count"]==2
    assert r["theories"][0]["candidate_ids"]==["a","b"]

def test_prediction_evaluation_against_expected_values():
    r=synthesize_candidate_theories(competition(),prediction_cases=[
      {"case_id":"p1","assignment":{"x":1,"y":2,"z":3,"w":2},
       "expected":{"a":True,"b":True,"c":True}}])
    assert all(c["matches_expected"] for c in r["theories"][0]["predictions"][0]["checks"])

def test_conflicting_equalities_flagged():
    comp=competition()
    comp["candidates"].append({"candidate_id":"e","relation":{"coefficients":{"x":1,"y":1},"sense":"==","rhs":8},"disposition":"SURVIVED_BOUNDED_CHALLENGES"})
    comp.pop("competition_sha256"); comp["competition_sha256"]=_digest(comp)
    r=synthesize_candidate_theories(comp)
    assert any(t["status"]=="CONTRADICTORY_CANDIDATE" for t in r["theories"])

def test_eliminated_candidates_excluded():
    r=synthesize_candidate_theories(competition())
    assert all("d" not in t["candidate_ids"] for t in r["theories"])

def test_competition_digest_tampering_rejected():
    comp=competition(); comp["candidates"][0]["disposition"]="ELIMINATED_BY_COUNTEREXAMPLE"
    with pytest.raises(ValueError): synthesize_candidate_theories(comp)

def test_registry_persists_synthesis_without_claim_promotion():
    comp=competition(); synthesis=synthesize_candidate_theories(comp)
    registry=ProofRegistry(claims=[Claim(id="C29",statement="candidate theory")])
    updated=register_theory_synthesis(registry,evidence_id="synth-1",claim_id="C29",source=comp,synthesis=synthesis)
    restored=ProofRegistry.from_dict(updated.to_dict())
    assert len(restored.theory_syntheses)==1
    assert restored.claims[0].status=="PROPOSED"

def test_synthesis_deterministic_and_hypothesis_only():
    a=synthesize_candidate_theories(competition())
    b=synthesize_candidate_theories(competition())
    assert a==b
    assert a["governance"]["theory_is_proven"] is False
