import hashlib
from pathlib import Path
import pytest
from imia.proof_revalidation_execution import execute_proof_revalidation

def env(tmp_path, name, *, version="Lean 4.15.0", deps=None):
    project=tmp_path/name; project.mkdir()
    (project/"lakefile.lean").write_text("import Lake\n")
    source=project/"Main.lean"; source.write_text("theorem sample : True := by trivial\n")
    return {"environment_id":name,"project_dir":str(project),"source_path":str(source),
            "lean_version":version,"project_commit":"commit-"+name,
            "dependencies":deps if deps is not None else [{"path":"lake-manifest.json","sha256":"a"*64}]}

def spec(e):
    path=Path(e["source_path"]); raw=path.read_bytes()
    return {"schema":"imia.reviewed-lean-specification.v1","specification_id":"S1",
      "target_claim_id":"C1","theorem_name":"sample","source_path":"Main.lean",
      "source_sha256":hashlib.sha256(raw).hexdigest(),"proposition":"True",
      "reviewer":"reviewer","reviewed_at":"2026-12-01T00:00:00Z",
      "review_attestation":"reviewed source and statement correspondence"}

def fake_result(*args, **kwargs):
    source=Path(args[0] if args else kwargs["project_dir"] / "Main.lean").read_bytes()
    return {"status":"LEAN_ACCEPTED","return_code":0,"source_sha256":hashlib.sha256(source).hexdigest(),
            "theorem_name":"sample","axiom_report_line":"'sample' does not depend on any axioms",
            "stdout":"","stderr":""}

def task():
    return {"queue_id":"Q1","event_id":"EV1","impact_analysis_sha256":"b"*64,
            "state":"REVALIDATION_IN_PROGRESS"}

def test_requires_in_progress_queue_and_two_distinct_environments(tmp_path, monkeypatch):
    import imia.proof_revalidation_execution as m
    a=env(tmp_path,"a"); b=env(tmp_path,"b")
    monkeypatch.setattr(m,"verify_sublemma",fake_result)
    with pytest.raises(ValueError,match="IN_PROGRESS"):
        execute_proof_revalidation({**task(),"state":"REVALIDATION_REQUIRED"},spec(a),a,b)
    with pytest.raises(ValueError,match="distinct IDs"):
        execute_proof_revalidation(task(),spec(a),a,{**b,"environment_id":"a"})

def test_two_successful_runs_emit_nonpromoting_review_evidence(tmp_path, monkeypatch):
    import imia.proof_revalidation_execution as m
    a=env(tmp_path,"a"); b=env(tmp_path,"b")
    monkeypatch.setattr(m,"verify_sublemma",fake_result)
    result=execute_proof_revalidation(task(),spec(a),a,b)
    assert result["status"]=="READY_FOR_REVIEW"
    assert result["evidence"]["axiom_audit"]["match"]
    assert result["claim_promoted"] is False
    assert result["evidence"]["review"]["proof_validity"]=="NOT_ASSESSED"

def test_failed_compilation_blocks_revalidation(tmp_path, monkeypatch):
    import imia.proof_revalidation_execution as m
    a=env(tmp_path,"a"); b=env(tmp_path,"b")
    def fail(*args,**kwargs):
        return {**fake_result(*args,**kwargs),"status":"LEAN_REJECTED","return_code":1}
    monkeypatch.setattr(m,"verify_sublemma",fail)
    result=execute_proof_revalidation(task(),spec(a),a,b)
    assert result["status"]=="REVALIDATION_BLOCKED"
    assert result["recommended_lifecycle_outcome"]=="INDETERMINATE"

def test_axiom_disagreement_blocks_revalidation(tmp_path, monkeypatch):
    import imia.proof_revalidation_execution as m
    a=env(tmp_path,"a"); b=env(tmp_path,"b")
    calls=[]
    def differing(*args,**kwargs):
        calls.append(1)
        line="'sample' does not depend on any axioms" if len(calls)==1 else "'sample' depends on axioms: [Classical.choice]"
        return {**fake_result(*args,**kwargs),"axiom_report_line":line}
    monkeypatch.setattr(m,"verify_sublemma",differing)
    result=execute_proof_revalidation(task(),spec(a),a,b)
    assert result["status"]=="REVALIDATION_BLOCKED"
    assert result["evidence"]["independent_comparison"]["status"]=="AXIOM_SET_DISAGREEMENT"

def test_environment_mismatch_blocks_revalidation(tmp_path, monkeypatch):
    import imia.proof_revalidation_execution as m
    a=env(tmp_path,"a"); b=env(tmp_path,"b",version="Lean 4.16.0")
    monkeypatch.setattr(m,"verify_sublemma",fake_result)
    result=execute_proof_revalidation(task(),spec(a),a,b)
    assert result["status"]=="REVALIDATION_BLOCKED"

def test_source_mismatch_before_execution_rejected(tmp_path, monkeypatch):
    import imia.proof_revalidation_execution as m
    a=env(tmp_path,"a"); b=env(tmp_path,"b")
    Path(b["source_path"]).write_text("theorem sample : False := by trivial\n")
    monkeypatch.setattr(m,"verify_sublemma",fake_result)
    with pytest.raises(ValueError,match="source artifacts differ"):
        execute_proof_revalidation(task(),spec(a),a,b)


def test_axiom_policy_requires_explicit_allowlist(tmp_path, monkeypatch):
    import imia.proof_revalidation_execution as m
    a=env(tmp_path,"a"); b=env(tmp_path,"b")
    def with_axiom(*args,**kwargs):
        return {**fake_result(*args,**kwargs),
                "axiom_report_line":"'sample' depends on axioms: [Classical.choice]"}
    monkeypatch.setattr(m,"verify_sublemma",with_axiom)
    blocked=execute_proof_revalidation(task(),spec(a),a,b)
    assert blocked["status"]=="REVALIDATION_BLOCKED"
    assert blocked["evidence"]["axiom_audit"]["policy_decision"]==[
        "UNREVIEWED_AXIOMS_PRESENT","UNREVIEWED_AXIOMS_PRESENT"]
    approved=execute_proof_revalidation(task(),spec(a),a,b,
                                        reviewed_axioms=("Classical.choice",))
    assert approved["status"]=="READY_FOR_REVIEW"
