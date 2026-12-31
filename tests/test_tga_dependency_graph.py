import pytest

from imia.tga_dependency_graph import assess_transformation_dependencies
from imia.tga_transformation_plan import create_transformation_plan


def plan(plan_id, dependencies=()):
    return create_transformation_plan(
        plan_id=plan_id,
        parent_gap_id="gap-1",
        source_state_digest="a" * 64,
        target_state_digest="b" * 64,
        source_gap_digest="c" * 64,
        preconditions=["source snapshot is current"],
        postconditions=["declared target invariant holds"],
        dependencies=list(dependencies),
        resource_budget={"time_seconds": 60, "max_operations": 10, "max_memory_mb": 128},
        risk_level="LOW",
    )


def test_linear_graph_returns_prerequisite_first_order():
    result = assess_transformation_dependencies([
        plan("finish", ["prepare"]), plan("prepare")
    ])
    assert result["status"] == "VALID"
    assert result["topological_order"] == ["prepare", "finish"]


def test_branching_diamond_graph_is_valid_and_deterministic():
    graph = [
        plan("d", ["b", "c"]), plan("c", ["a"]),
        plan("b", ["a"]), plan("a"),
    ]
    first = assess_transformation_dependencies(graph)
    second = assess_transformation_dependencies(list(reversed(graph)))
    assert first["status"] == "VALID"
    assert first["topological_order"] == ["a", "b", "c", "d"]
    assert first["topological_order"] == second["topological_order"]


def test_independent_nodes_use_lexical_tie_breaking():
    result = assess_transformation_dependencies([plan("z"), plan("a"), plan("m")])
    assert result["topological_order"] == ["a", "m", "z"]


def test_missing_dependency_blocks_plan_and_all_dependents():
    result = assess_transformation_dependencies([
        plan("downstream", ["middle"]), plan("middle", ["absent"])
    ])
    assert result["status"] == "BLOCKED"
    assert result["missing_dependencies"] == {"middle": ["absent"]}
    states = {row["plan_id"]: row["status"] for row in result["plan_results"]}
    assert states == {"downstream": "BLOCKED", "middle": "BLOCKED"}
    assert result["topological_order"] == []


def test_cycle_members_and_downstream_dependents_are_blocked():
    result = assess_transformation_dependencies([
        plan("a", ["b"]), plan("b", ["a"]), plan("c", ["b"])
    ])
    assert result["cycle_plan_ids"] == ["a", "b"]
    assert all(row["status"] == "BLOCKED" for row in result["plan_results"])
    assert result["topological_order"] == []


def test_self_cycle_is_reported_even_if_plan_contract_is_invalid():
    # The plan constructor correctly rejects self-dependencies; tamper with a
    # valid digest-bound plan to exercise fail-closed graph diagnostics.
    item = plan("self")
    item["dependencies"] = ["self"]
    result = assess_transformation_dependencies([item])
    assert result["status"] == "BLOCKED"
    assert result["cycle_plan_ids"] == ["self"]
    assert "self" in result["invalid_plan_ids"]


def test_invalid_plan_blocks_dependents():
    invalid = plan("bad")
    invalid["execution"] = "AUTHORIZED"
    result = assess_transformation_dependencies([invalid, plan("next", ["bad"])])
    assert result["invalid_plan_ids"] == ["bad"]
    states = {row["plan_id"]: row["status"] for row in result["plan_results"]}
    assert states == {"bad": "BLOCKED", "next": "BLOCKED"}


def test_duplicate_ids_and_malformed_input_fail_closed():
    with pytest.raises(ValueError, match="sequence"):
        assess_transformation_dependencies("not-a-sequence")
    result = assess_transformation_dependencies([plan("same"), plan("same"), None])
    assert result["status"] == "BLOCKED"
    assert any("duplicate plan_id" in error for error in result["input_errors"])
    assert any("plans[2]" in error for error in result["input_errors"])


def test_empty_graph_is_valid_but_never_authorizes_execution():
    result = assess_transformation_dependencies([])
    assert result["status"] == "VALID"
    assert result["topological_order"] == []
    assert result["execution"] == "NOT_AUTHORIZED"
    assert result["authorization"] == "NOT_REQUESTED"
    assert result["gap_closure"] == "NOT_AUTHORIZED"


def test_graph_result_never_promotes_plan_authority():
    result = assess_transformation_dependencies([plan("only")])
    assert result["execution"] == "NOT_AUTHORIZED"
    assert result["authorization"] == "NOT_REQUESTED"
    assert result["gap_closure"] == "NOT_AUTHORIZED"


def test_deep_dependency_chain_does_not_hit_recursion_limit():
    count = 1100
    graph = [plan(f"node-{index:04d}", [f"node-{index - 1:04d}"])
             for index in range(1, count)]
    graph.append(plan("node-0000"))
    result = assess_transformation_dependencies(graph)
    assert result["status"] == "VALID"
    assert len(result["topological_order"]) == count
    assert result["topological_order"][0] == "node-0000"
    assert result["topological_order"][-1] == f"node-{count - 1:04d}"


def test_deep_blocked_chain_propagates_without_repeated_full_graph_scans():
    count = 1100
    graph = [plan(f"node-{index:04d}", [f"node-{index - 1:04d}"])
             for index in range(1, count)]
    graph.append(plan("node-0000", ["missing-root"]))
    result = assess_transformation_dependencies(graph)
    assert result["status"] == "BLOCKED"
    assert len(result["plan_results"]) == count
    assert all(row["status"] == "BLOCKED" for row in result["plan_results"])
