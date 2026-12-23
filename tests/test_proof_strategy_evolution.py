import hashlib
import pytest
from imia.proof_strategy_evolution import plan_recursive_proof_strategy

def goal(goal_id, proposition, depends_on=None, strategies=None):
    return {"goal_id": goal_id, "proposition": proposition, "depends_on": depends_on if depends_on is not None else [], "strategies": strategies if strategies is not None else ["simp"]}

def accepted(goal_id, proposition, evidence_id="ev-1"):
    return {"goal_id": goal_id, "status": "LEAN_ACCEPTED",
            "proposition_sha256": hashlib.sha256(proposition.encode()).hexdigest(),
            "source_sha256": "1"*64, "artifact_sha256": "2"*64,
            "artifact_path": f"formal/{goal_id}.lean", "evidence_id": evidence_id}

def test_builds_recursive_prerequisite_first_strategy_tree():
    r=plan_recursive_proof_strategy(root_goal_id="root", goals=[goal("root","A -> C",["middle"]),goal("middle","A -> B",["base"]),goal("base","A")])
    assert r["dependency_order"] == ["base","middle","root"]
    assert r["ready_goal_ids"] == ["base"] and r["blocked_goal_ids"] == ["middle","root"]
    assert not r["root_goal_accepted"]

def test_detects_dependency_cycle_and_reports_cycle_path():
    r=plan_recursive_proof_strategy(root_goal_id="a",goals=[goal("a","A",["b"]),goal("b","B",["a"])])
    assert r["status"] == "CYCLE_DETECTED" and r["cycle_path"][0] == r["cycle_path"][-1]

def test_rejects_unknown_dependencies():
    with pytest.raises(ValueError,match="unknown dependencies"):
        plan_recursive_proof_strategy(root_goal_id="a",goals=[goal("a","A",["missing"])])

def test_reuses_only_exact_lean_accepted_subgoal_evidence():
    r=plan_recursive_proof_strategy(root_goal_id="root",goals=[goal("root","P -> Q",["lemma"]),goal("lemma","P")],accepted_subgoal_evidence={"lemma":accepted("lemma","P","proof-123")})
    node=next(x for x in r["strategy_nodes"] if x["goal_id"]=="lemma")
    assert node["status"]=="REUSED_VERIFIED_SUBGOAL" and node["reused_evidence_id"]=="proof-123"
    assert r["ready_goal_ids"] == ["root"]

def test_rejects_reuse_when_proposition_digest_differs():
    r=plan_recursive_proof_strategy(root_goal_id="lemma",goals=[goal("lemma","P prime")],accepted_subgoal_evidence={"lemma":accepted("lemma","P")})
    assert r["strategy_nodes"][0]["status"]=="READY_FOR_SEARCH"

def test_rejects_reuse_without_artifact_digest_or_evidence_id():
    e=accepted("lemma","P"); e.pop("artifact_sha256")
    r=plan_recursive_proof_strategy(root_goal_id="lemma",goals=[goal("lemma","P")],accepted_subgoal_evidence={"lemma":e})
    assert r["strategy_nodes"][0]["status"]=="READY_FOR_SEARCH"

def test_marks_goal_without_strategy_as_dead_end():
    r=plan_recursive_proof_strategy(root_goal_id="root",goals=[goal("root","R",strategies=[])])
    assert r["strategy_nodes"][0]["status"]=="DEAD_END"

def test_enforces_recursive_depth_bound():
    r=plan_recursive_proof_strategy(root_goal_id="c",goals=[goal("a","A"),goal("b","B",["a"]),goal("c","C",["b"])],max_depth=1)
    assert next(x for x in r["strategy_nodes"] if x["goal_id"]=="c")["status"]=="DEPTH_LIMIT"

def test_enforces_node_bound():
    with pytest.raises(ValueError,match="max_nodes"):
        plan_recursive_proof_strategy(root_goal_id="a",goals=[goal("a","A"),goal("b","B")],max_nodes=1)

def test_children_alone_never_mark_root_as_proved():
    r=plan_recursive_proof_strategy(root_goal_id="root",goals=[goal("root","P -> Q",["lemma"]),goal("lemma","P")],accepted_subgoal_evidence={"lemma":accepted("lemma","P")})
    assert not r["root_goal_accepted"]
    assert r["governance"]["subgoal_acceptance_implies_root_proof"] is False

def test_root_requires_exact_verified_composition_artifact():
    e=accepted("root","P -> Q","composition-1")
    r=plan_recursive_proof_strategy(root_goal_id="root",goals=[goal("root","P -> Q")],root_composition_evidence=e)
    assert r["status"]=="ROOT_GOAL_ACCEPTED" and r["root_composition_evidence_id"]=="composition-1"

def test_root_composition_digest_mismatch_is_not_accepted():
    r=plan_recursive_proof_strategy(root_goal_id="root",goals=[goal("root","P -> Q")],root_composition_evidence=accepted("root","different"))
    assert not r["root_goal_accepted"]

def test_strategy_digest_is_deterministic():
    gs=[goal("root","A",["leaf"]),goal("leaf","B")]
    assert plan_recursive_proof_strategy(root_goal_id="root",goals=gs)==plan_recursive_proof_strategy(root_goal_id="root",goals=gs)

def test_rejects_duplicate_goal_ids():
    with pytest.raises(ValueError,match="duplicate goal_id"):
        plan_recursive_proof_strategy(root_goal_id="a",goals=[goal("a","A"),goal("a","A")])
