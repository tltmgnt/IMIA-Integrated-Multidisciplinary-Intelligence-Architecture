import hashlib, subprocess, pytest
from imia.lean_sublemma_runner import SPEC_SCHEMA, verify_sublemma
def setup(tmp):
 p=tmp/"lean"; p.mkdir(); (p/"lakefile.lean").write_text("import Lake\n")
 s=p/"IMIA"/"C.lean"; s.parent.mkdir(); s.write_text("import Mathlib\nnamespace C\ntheorem t (n : Nat) : n + 0 = n := by simp\nend C\n")
 spec={"schema":SPEC_SCHEMA,"specification_id":"S1","target_claim_id":"C1","theorem_name":"C.t","source_path":"IMIA/C.lean","source_sha256":hashlib.sha256(s.read_bytes()).hexdigest(),"proposition":"For all n, n+0=n.","reviewer":"reviewer-1","reviewed_at":"2026-12-21T12:00:00Z","review_attestation":"I attest the declaration matches the proposition after review."}
 return p,s,spec
def test_manifest_required_fields(tmp_path):
 p,s,m=setup(tmp_path); m["review_attestation"]=""
 with pytest.raises(ValueError,match="review_attestation"): verify_sublemma(s,project_dir=p,approved_specification=m)
def test_digest_binding(tmp_path):
 p,s,m=setup(tmp_path); s.write_text(s.read_text()+"-- changed\n")
 with pytest.raises(ValueError,match="SHA-256"): verify_sublemma(s,project_dir=p,approved_specification=m)
def test_path_binding(tmp_path):
 p,s,m=setup(tmp_path); m["source_path"]="IMIA/other.lean"
 with pytest.raises(ValueError,match="path"): verify_sublemma(s,project_dir=p,approved_specification=m)
def test_schema_binding(tmp_path):
 p,s,m=setup(tmp_path); m["schema"]="bad"
 with pytest.raises(ValueError,match="schema"): verify_sublemma(s,project_dir=p,approved_specification=m)
def test_proof_escape_rejected(tmp_path):
 p,s,m=setup(tmp_path); s.write_text("-- sorry\n"); m["source_sha256"]=hashlib.sha256(s.read_bytes()).hexdigest()
 with pytest.raises(ValueError,match="forbidden"): verify_sublemma(s,project_dir=p,approved_specification=m)
def test_lean_result_stays_unpromoted(tmp_path,monkeypatch):
 p,s,m=setup(tmp_path)
 def fake(cmd,**kw): return subprocess.CompletedProcess(cmd,0,"C.t depends on axioms: [propext]\n","")
 monkeypatch.setattr(subprocess,"run",fake)
 r=verify_sublemma(s,project_dir=p,approved_specification=m)
 assert r["status"]=="LEAN_ACCEPTED" and r["target_claim_id"]=="C1"
 assert r["claim_promoted"] is False and r["proof_registry_mutated"] is False
def test_invalid_timeout(tmp_path):
 p,s,m=setup(tmp_path)
 with pytest.raises(ValueError,match="timeout"): verify_sublemma(s,project_dir=p,approved_specification=m,timeout_seconds=0)
