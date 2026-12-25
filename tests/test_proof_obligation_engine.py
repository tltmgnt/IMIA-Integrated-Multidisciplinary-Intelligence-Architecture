import pytest

from imia.proof_obligation_engine import (
    evaluate_claim_obligations,
    verify_claim_obligations_fingerprint,
)


def e(i,o,k,commit="c1"):
    return {"id":i,"obligation_id":o,"kind":k,"status":"reviewed","artifact_digest":"sha256:"+i,"source_commit":commit}

def build(**kw):
    a={"claim_id":"qv-claim","claim_statement":"Target property under explicit assumptions","reviewed_commit":"c1","obligations":[{"id":"hyp","kind":"hypothesis","statement":"Generic stability."},{"id":"lem","kind":"lemma","statement":"Finite identity.","depends_on":["hyp"]},{"id":"thm","kind":"theorem","statement":"General implication.","depends_on":["lem"]}],"evidence":[]}
    a.update(kw); return evaluate_claim_obligations(**a)

def test_computation_does_not_discharge_theorem():
    r=build(evidence=[e("c","lem","computation")])
    assert r["obligations"]["lem"]["status"]=="COMPUTATIONALLY_SUPPORTED"
    assert r["claim_state"]=="COMPUTATIONALLY_SUPPORTED"

def test_formal_artifact_requires_human_review():
    r=build(evidence=[e("a","hyp","assumption"),e("p","lem","formal_proof")])
    assert r["obligations"]["lem"]["status"]=="PROOF_REVIEW_REQUIRED"

def test_commit_bound_reviewed_proof_closes_tracker():
    evidence=[e("a","hyp","assumption"),e("p1","lem","formal_proof"),e("r1","lem","human_proof_review"),e("p2","thm","formal_proof"),e("r2","thm","human_proof_review")]
    review={"status":"verified","reviewed_commit":"c1","reviewer":"independent reviewer","report_digest":"sha256:review"}
    assert build(evidence=evidence,review=review)["claim_state"]=="PROOF_REVIEWED"

def test_stale_evidence_does_not_count():
    assert build(evidence=[e("c","lem","computation","old")])["obligations"]["lem"]["status"]=="OPEN"

def test_reviewed_counterexample_refutes():
    assert build(evidence=[e("x","thm","counterexample")])["claim_state"]=="REFUTED"

def test_unknown_dependency_and_cycle_rejected():
    with pytest.raises(ValueError,match="unknown"): build(obligations=[{"id":"a","kind":"lemma","statement":"A","depends_on":["z"]}])
    cyc=[{"id":"a","kind":"lemma","statement":"A","depends_on":["b"]},{"id":"b","kind":"lemma","statement":"B","depends_on":["a"]}]
    with pytest.raises(ValueError,match="cycle"): build(obligations=cyc)

def test_duplicate_evidence_id_rejected():
    with pytest.raises(ValueError,match="duplicate evidence"): build(evidence=[e("x","lem","computation"),e("x","thm","computation")])

def test_fingerprint_detects_mutation():
    r=build(); assert verify_claim_obligations_fingerprint(r)
    r["claim_state"]="PROOF_REVIEWED"
    assert not verify_claim_obligations_fingerprint(r)

def test_unresolved_theorem_stays_blocked():
    r=build()
    assert r["claim_state"]=="BLOCKED"
    assert "thm" in r["unresolved_obligations"]
