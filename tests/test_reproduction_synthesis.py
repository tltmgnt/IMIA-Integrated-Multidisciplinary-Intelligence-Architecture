from imia.execution_envelope import append_execution, create_execution_envelope
from imia.reproduction_synthesis import build_reproduction_index, assess_campaign_reproductions

def env(run_id, replay="NONE", parent=None, status="COMPLETED", output=None, impl="a"):
    return create_execution_envelope(cycle_id="c",campaign_id="riemann-hypothesis",run_id=run_id,
        source_commit="abc",implementation_id=impl,code_digest="d",started_at="s",completed_at="e",
        status=status,parameters={},inputs={"x":1},environment={"python":"3.12"},
        output=output if status=="COMPLETED" else None,
        error=None if status=="COMPLETED" else {"type":"RuntimeError","message":"failed"},
        replay_kind=replay,replay_of=parent)

def test_missing_reproduction(tmp_path):
    p=tmp_path/"ledger.jsonl"; append_execution(p,env("primary",output={"x":1}))
    result=assess_campaign_reproductions(["primary"],build_reproduction_index(p))
    assert result["state"]=="MISSING"

def test_matching_output_does_not_claim_scientific_independence(tmp_path):
    p=tmp_path/"ledger.jsonl"; append_execution(p,env("primary",output={"x":1}))
    append_execution(p,env("replica","INDEPENDENT_IMPLEMENTATION","primary",
        output={"comparison":{"matches_primary":True}} ,impl="b"))
    result=assess_campaign_reproductions(["primary"],build_reproduction_index(p))
    assert result["state"]=="MATCHED_OUTPUT"
    assert result["scientific_independence_established"] is False

def test_mismatch_requires_review(tmp_path):
    p=tmp_path/"ledger.jsonl"; append_execution(p,env("primary",output={"x":1}))
    append_execution(p,env("replica","INDEPENDENT_IMPLEMENTATION","primary",
        output={"comparison":{"matches_primary":False}},impl="b"))
    assert assess_campaign_reproductions(["primary"],build_reproduction_index(p))["state"]=="REVIEW_REQUIRED"

def test_failed_reproduction_is_not_a_mismatch(tmp_path):
    p=tmp_path/"ledger.jsonl"; append_execution(p,env("primary",output={"x":1}))
    append_execution(p,env("replica","INDEPENDENT_IMPLEMENTATION","primary",status="FAILED",impl="b"))
    result=assess_campaign_reproductions(["primary"],build_reproduction_index(p))
    assert result["state"]=="REPRODUCTION_FAILED_OR_INCOMPLETE"

def test_invalid_ledger_fails_closed(tmp_path):
    p=tmp_path/"ledger.jsonl"; p.write_text("{bad}\n")
    assert assess_campaign_reproductions(["primary"],build_reproduction_index(p))["state"]=="INVALID_LEDGER"

def test_partial_coverage_is_not_confirmation(tmp_path):
    p=tmp_path/"ledger.jsonl"; append_execution(p,env("primary",output={"x":1}))
    assert assess_campaign_reproductions(["primary","absent"],build_reproduction_index(p))["state"]=="PARTIAL"
