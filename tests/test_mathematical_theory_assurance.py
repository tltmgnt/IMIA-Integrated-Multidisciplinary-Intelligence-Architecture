import json
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import pytest

from imia.proof_registry import Claim, ProofRegistry
from imia.mathematical_theory_assurance import verify_theory_formalization

def digest(x):
    return sha256(json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()

def theory():
    x={"schema":"imia.candidate-theory-synthesis/1.0","theories":[
        {"theory_id":"t1","relations":[{"candidate_id":"c1","relation":{"coefficients":{"x":1},"sense":"==","rhs":2}}]}]}
    x["synthesis_sha256"]=digest(x)
    return x

def fake_formal(path, **kw):
    record={"theorem_name":kw["theorem_name"],"claim_id":kw["claim_id"],
      "source_sha256":"a"*64,"execution":{"formal_check_status":"FORMAL_CHECK_PASSED"}}
    reg=kw["registry"].to_dict()
    reg["formal_checks"]=[{"id":kw["evidence_id"],"claim_id":kw["claim_id"],
      "theorem_name":kw["theorem_name"],"formal_check_status":"FORMAL_CHECK_PASSED",
      "artifact_sha256":"a"*64,"record":record}]
    return {"source_sha256":"a"*64,"execution":{"formal_check_status":"FORMAL_CHECK_PASSED"},
      "updated_registry":reg}

def fake_audit(*a,**kw):
    x={"status":"AXIOM_AUDIT_COMPLETE","source_sha256":"a"*64,"axioms":[],
       "axiom_set_complete":True}
    x["audit_sha256"]=digest(x)
    return x

def test_rejects_tampered_synthesis():
    x=theory(); x["theories"]=[]
    with pytest.raises(ValueError,match="digest"):
        verify_theory_formalization(x,candidate_id="c1",proof_path="p.lean",
            theorem_name="t",claim_id="c",registry=ProofRegistry(claims=[Claim("c","claim")]),
            formal_check_id="f",axiom_audit_id="a")

def test_rejects_unknown_candidate():
    with pytest.raises(ValueError,match="exactly one"):
        verify_theory_formalization(theory(),candidate_id="missing",proof_path="p.lean",
            theorem_name="t",claim_id="c",registry=ProofRegistry(claims=[Claim("c","claim")]),
            formal_check_id="f",axiom_audit_id="a")

def test_compiles_and_audits_without_auto_approval(tmp_path):
    p=tmp_path/"x.lean"; p.write_text("theorem t : True := by trivial")
    with patch("imia.mathematical_theory_assurance.verify_lean_artifact",side_effect=fake_formal), \
         patch("imia.mathematical_theory_assurance.audit_lean_axioms",side_effect=fake_audit):
        result=verify_theory_formalization(theory(),candidate_id="c1",proof_path=p,
          theorem_name="t",claim_id="c",registry=ProofRegistry(claims=[Claim("c","claim")]),
          formal_check_id="f",axiom_audit_id="a")
    assert result["statement_traceability_status"]=="NEEDS_REVIEW"
    assert result["governance"]["automatic_claim_promotion"] is False
    assert result["axiom_audit_registered"] is True

def test_requires_explicit_reviewer_attestation(tmp_path):
    p=tmp_path/"x.lean"; p.write_text("theorem t : True := by trivial")
    with patch("imia.mathematical_theory_assurance.verify_lean_artifact",side_effect=fake_formal), \
         patch("imia.mathematical_theory_assurance.audit_lean_axioms",side_effect=fake_audit):
        result=verify_theory_formalization(theory(),candidate_id="c1",proof_path=p,
          theorem_name="t",claim_id="c",registry=ProofRegistry(claims=[Claim("c","claim")]),
          formal_check_id="f",axiom_audit_id="a",reviewer="reviewer",
          review_record_id="rr",review_id="r",statement_match=True,mapping_rationale="Reviewed")
    assert result["statement_traceability_status"]=="APPROVED"

def test_incomplete_reviewer_attestation_rejected(tmp_path):
    p=tmp_path/"x.lean"; p.write_text("theorem t : True := by trivial")
    with patch("imia.mathematical_theory_assurance.verify_lean_artifact",side_effect=fake_formal), \
         patch("imia.mathematical_theory_assurance.audit_lean_axioms",side_effect=fake_audit):
        with pytest.raises(ValueError,match="complete reviewer"):
            verify_theory_formalization(theory(),candidate_id="c1",proof_path=p,
              theorem_name="t",claim_id="c",registry=ProofRegistry(claims=[Claim("c","claim")]),
              formal_check_id="f",axiom_audit_id="a",reviewer="reviewer")
