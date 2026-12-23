import pytest
from imia.proof_registry import (AxiomAuditEvidence, Claim, FormalCheckEvidence,
    IndependentReproductionEvidence, KernelConsensusEvidence, ProofRegistry,
    TheoremClaimTraceability)
from imia.tectx_evidence_governance import assess_claim_evidence, authorize_claim_transition

H="a"*64
def registry():
    return ProofRegistry(
      claims=[Claim("C1","Theorem statement","UNDER_REVIEW")],
      formal_checks=[FormalCheckEvidence("F1","C1","T.sample","FORMAL_CHECK_PASSED",H,{})],
      traceability_reviews=[TheoremClaimTraceability("T1","C1","F1","APPROVED",True,"reviewer","R1","statement correspondence",(),H)],
      axiom_audits=[AxiomAuditEvidence("A1","F1","AXIOM_AUDIT_COMPLETE",H,"b"*64,(),"AXIOMS_WITHIN_REVIEWED_ALLOWLIST",{})],
      independent_reproductions=[IndependentReproductionEvidence("R1","env-a","env-b","INDEPENDENT_REPRODUCTION_MATCH",H,"c"*64,{})],
      kernel_consensus=[KernelConsensusEvidence("K1","KERNEL_CONSENSUS_MATCH",("env-a","env-b","env-c"),H,"d"*64,{})])

def freshness(state="CURRENT",queue="REVALIDATED"):
    return {"state":state,"revalidation_queue_state":queue,"evidence_sha256":"e"*64}

def assessment(r=None,**kw):
    return assess_claim_evidence(r or registry(),claim_id="C1",formal_check_id="F1",
      traceability_review_id="T1",axiom_audit_id="A1",reproduction_ids=("R1",),
      kernel_consensus_id="K1",freshness=freshness(),**kw)

def test_all_gates_pass_but_assessment_does_not_mutate_claim():
    r=registry(); result=assessment(r)
    assert result["eligible_for_positive_transition"] is True
    assert r.claims[0].status=="UNDER_REVIEW"

def test_stale_or_pending_revalidation_blocks_positive_transition():
    r=registry()
    a=assess_claim_evidence(r,claim_id="C1",formal_check_id="F1",traceability_review_id="T1",
      axiom_audit_id="A1",reproduction_ids=("R1",),kernel_consensus_id="K1",
      freshness=freshness("REVALIDATION_REQUIRED","REVALIDATION_REQUIRED"))
    assert "freshness_current" in a["blockers"]
    with pytest.raises(ValueError,match="blocked"):
        authorize_claim_transition(r,a,decision="SUPPORTED",approval_id="P1",
          reviewer="human",reviewed_at="2026-12-01T00:00:00Z",rationale="reviewed")

def test_missing_traceability_and_axiom_policy_block():
    r=registry(); r.traceability_reviews=[]; r.axiom_audits=[]
    a=assessment(r)
    assert "traceability_approved" in a["blockers"]
    assert "axiom_audit_complete" in a["blockers"]

def test_mismatched_artifact_digest_blocks():
    r=registry()
    r.axiom_audits=[AxiomAuditEvidence("A1","F1","AXIOM_AUDIT_COMPLETE","f"*64,"b"*64,(),"AXIOMS_WITHIN_REVIEWED_ALLOWLIST",{})]
    assert "artifact_digest_consistent" in assessment(r)["blockers"]

def test_reproduction_and_consensus_disagreement_block():
    r=registry()
    r.independent_reproductions=[IndependentReproductionEvidence("R1","env-a","env-b","REPRODUCTION_MISMATCH",H,"c"*64,{})]
    r.kernel_consensus=[KernelConsensusEvidence("K1","AXIOM_SET_DISAGREEMENT",("env-a","env-b"),H,"d"*64,{})]
    a=assessment(r)
    assert "reproduction_matches" in a["blockers"]
    assert "kernel_consensus_match" in a["blockers"]

def test_human_approval_is_required_for_supported_transition():
    r=registry(); a=assessment(r)
    result=authorize_claim_transition(r,a,decision="SUPPORTED",approval_id="P1",
      reviewer="authorized reviewer",reviewed_at="2026-12-02T10:00:00Z",
      rationale="All required evidence reviewed and claim statement matched.")
    assert result["registry"].claims[0].status=="SUPPORTED"
    assert r.claims[0].status=="UNDER_REVIEW"
    assert result["approval"]["assessment_sha256"]==a["assessment_sha256"]

def test_reproduced_requires_all_gates_and_records_all_evidence_ids():
    r=registry(); a=assessment(r)
    result=authorize_claim_transition(r,a,decision="REPRODUCED",approval_id="P2",
      reviewer="reviewer",reviewed_at="2026-12-02T10:00:00+00:00",rationale="Independent reproduction reviewed.")
    assert result["registry"].claims[0].status=="REPRODUCED"
    assert set(result["registry"].claims[0].evidence_ids)=={"F1","T1","A1","R1","K1"}

def test_assessment_tampering_is_detected():
    r=registry(); a=assessment(r); a["gates"]["formal_check_passed"]=False
    with pytest.raises(ValueError,match="digest mismatch"):
        authorize_claim_transition(r,a,decision="SUPPORTED",approval_id="P3",
          reviewer="reviewer",reviewed_at="2026-12-02T10:00:00Z",rationale="review")

def test_positive_transition_rejects_unknown_decision_and_bad_timestamp():
    r=registry(); a=assessment(r)
    with pytest.raises(ValueError):
        authorize_claim_transition(r,a,decision="PROMOTED",approval_id="P4",
          reviewer="reviewer",reviewed_at="2026-12-02T10:00:00Z",rationale="review")
    with pytest.raises(ValueError,match="timezone"):
        authorize_claim_transition(r,a,decision="SUPPORTED",approval_id="P5",
          reviewer="reviewer",reviewed_at="2026-12-02T10:00:00",rationale="review")


def test_recomputed_digest_cannot_forge_registry_evidence_gates():
    import hashlib, json
    r=registry(); a=assessment(r)
    a["gates"]["formal_check_passed"]=False
    a["blockers"]=["formal_check_passed"]
    a["eligible_for_positive_transition"]=True
    body={k:v for k,v in a.items() if k!="assessment_sha256"}
    a["assessment_sha256"]=hashlib.sha256(json.dumps(body,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()).hexdigest()
    with pytest.raises(ValueError,match="current registry evidence"):
        authorize_claim_transition(r,a,decision="SUPPORTED",approval_id="P6",
          reviewer="reviewer",reviewed_at="2026-12-02T10:00:00Z",rationale="review")
