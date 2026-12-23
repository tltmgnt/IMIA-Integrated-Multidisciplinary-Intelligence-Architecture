import pytest
from imia import proof_strategy_execution as m


def goals():
    return [{"goal_id":"root","proposition":"Q","depends_on":["lemma"],"strategies":["simp"]},
            {"goal_id":"lemma","proposition":"P","depends_on":[],"strategies":["simp"]}]


def jobs():
    return {k: {"lean_proposition":p,"candidate":{"candidate_id":k},
                "theorem_name":k,"reviewed_specifications":{}}
            for k,p in [("root","Q"),("lemma","P")]}


def fake(**kw):
    from hashlib import sha256
    return {"attempt_count":1,"search_outcome":"CANDIDATE_ACCEPTED_BY_LEAN",
            "proposition_sha256":sha256(kw["lean_proposition"].encode()).hexdigest(),
            "search_evidence_sha256":"a"*64}


def test_executes_prerequisites_first(monkeypatch):
    calls=[]
    def run(**kw):
        calls.append(kw["candidate"]["candidate_id"])
        return fake(**kw)
    monkeypatch.setattr(m,"run_bounded_proof_search",run)
    r=m.execute_proof_strategy(root_goal_id="root",goals=goals(),jobs=jobs(),project_dir=".")
    assert calls==["lemma","root"]
    assert r["root_search_accepted"] and not r["governance"]["composition_semantics_verified"]


def test_missing_lemma_blocks_root(monkeypatch):
    monkeypatch.setattr(m,"run_bounded_proof_search",fake)
    j=jobs(); del j["lemma"]
    r=m.execute_proof_strategy(root_goal_id="root",goals=goals(),jobs=j,project_dir=".")
    assert r["results"][-1]["status"]=="BLOCKED_BY_DEPENDENCY"
    assert not r["root_search_accepted"]


def test_budget_blocks_root(monkeypatch):
    monkeypatch.setattr(m,"run_bounded_proof_search",fake)
    r=m.execute_proof_strategy(root_goal_id="root",goals=goals(),jobs=jobs(),project_dir=".",max_total_attempts=1)
    assert r["results"][-1]["status"]=="ATTEMPT_BUDGET_EXHAUSTED"
    assert not r["root_search_accepted"]


def test_mismatched_proposition_not_executed(monkeypatch):
    monkeypatch.setattr(m,"run_bounded_proof_search",fake)
    j=jobs(); j["lemma"]["lean_proposition"]="False"
    r=m.execute_proof_strategy(root_goal_id="root",goals=goals(),jobs=j,project_dir=".")
    assert r["results"][0]["status"]=="MISSING_OR_MISMATCHED_JOB"


def test_rejected_lemma_blocks_root(monkeypatch):
    monkeypatch.setattr(m,"run_bounded_proof_search",lambda **kw: {"attempt_count":1,"search_outcome":"NO_ACCEPTED_CANDIDATE"})
    r=m.execute_proof_strategy(root_goal_id="root",goals=goals(),jobs=jobs(),project_dir=".")
    assert not r["root_search_accepted"] and r["results"][-1]["status"]=="BLOCKED_BY_DEPENDENCY"


def test_cycle_never_executes(monkeypatch):
    g=goals(); g[1]["depends_on"]=["root"]
    monkeypatch.setattr(m,"run_bounded_proof_search",lambda **kw: pytest.fail("unexpected execution"))
    r=m.execute_proof_strategy(root_goal_id="root",goals=g,jobs=jobs(),project_dir=".")
    assert r["plan_status"]=="CYCLE_DETECTED" and not r["results"]


def test_execution_error_is_recorded(monkeypatch):
    def fail(**kw): raise OSError("unavailable")
    monkeypatch.setattr(m,"run_bounded_proof_search",fail)
    r=m.execute_proof_strategy(root_goal_id="root",goals=goals(),jobs=jobs(),project_dir=".")
    assert r["results"][0]["status"]=="EXECUTION_ERROR"
    assert not r["root_search_accepted"]


def test_invalid_budget_rejected():
    with pytest.raises(ValueError):
        m.execute_proof_strategy(root_goal_id="root",goals=goals(),jobs=jobs(),project_dir=".",max_total_attempts=0)
