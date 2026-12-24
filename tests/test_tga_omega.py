import pytest

from imia.tga_omega import (
    GapDefinition,
    RecursiveTGAAnalyzer,
    TopologyState,
    analyze_recursive_gap,
    compare_topologies,
)


def state(nodes=(), edges=(), constraints=None, evidence=None):
    return TopologyState(
        nodes=tuple(nodes),
        edges=tuple(tuple(edge) for edge in edges),
        constraints=constraints or {},
        evidence=evidence or {},
    )


def test_exact_match_has_no_declared_gaps():
    graph = state(("a", "b"), (("a", "b"),), {"mode": "safe"}, {"proof": "VERIFIED"})
    result = compare_topologies(graph, graph)
    assert result["status"] == "NO_DECLARED_GAPS"
    assert result["gap_count"] == 0


def test_comparison_reports_nodes_edges_constraints_and_evidence():
    current = state(("a", "x"), (("a", "x"),), {"mode": "draft"}, {"proof": "MISSING"})
    target = state(("a", "b"), (("a", "b"),), {"mode": "safe"}, {"proof": "VERIFIED"})
    result = compare_topologies(current, target)
    assert result["status"] == "GAPS_IDENTIFIED"
    assert result["gaps"]["missing_nodes"] == ["b"]
    assert result["gaps"]["extra_nodes"] == ["x"]
    assert result["gaps"]["missing_edges"] == [["a", "b"]]
    assert result["gaps"]["extra_edges"] == [["a", "x"]]
    assert result["gaps"]["constraint_mismatches"]["mode"] == {
        "current": "draft", "target": "safe"
    }
    assert result["gaps"]["evidence_gaps"]["proof"]["required"] == "VERIFIED"


def test_graph_invariants_include_components_and_cycle_rank():
    tree = state(("a", "b", "c"), (("a", "b"), ("b", "c")))
    triangle = state(("a", "b", "c"), (("a", "b"), ("b", "c"), ("a", "c")))
    result = compare_topologies(tree, triangle)
    assert result["current_invariants"]["component_count"] == 1
    assert result["current_invariants"]["cycle_rank"] == 0
    assert result["target_invariants"]["cycle_rank"] == 1
    assert result["gaps"]["invariant_deltas"]["cycle_rank"] == 1


def test_recursive_analysis_decomposes_explicit_child_gaps():
    leaf = GapDefinition("leaf", "Evidence subgap", state(("e",)), state(
        ("e",), constraints={"review": "complete"}
    ))
    root = GapDefinition("root", "Research capability", state(("a",)), state(
        ("a", "b"), (("a", "b"),)
    ), children=(leaf,))
    result = analyze_recursive_gap(root)
    assert result["analysis_status"] == "ANALYZED"
    assert result["visited_nodes"] == 2
    assert result["root"]["comparison"]["gap_count"] > 0
    assert result["root"]["children"][0]["gap_id"] == "leaf"


def test_depth_limit_is_reported_not_silently_accepted():
    child = GapDefinition("child", "Child", state(), state())
    root = GapDefinition("root", "Root", state(), state(), children=(child,))
    result = RecursiveTGAAnalyzer(max_depth=0).analyze(root)
    assert result["analysis_status"] == "INCOMPLETE"
    assert result["truncated"] is True
    assert result["root"]["children"][0]["status"] == "DEPTH_LIMIT"


def test_node_budget_is_reported():
    children = tuple(
        GapDefinition(f"child-{i}", f"Child {i}", state(), state())
        for i in range(3)
    )
    root = GapDefinition("root", "Root", state(), state(), children=children)
    result = RecursiveTGAAnalyzer(max_nodes=2).analyze(root)
    assert result["analysis_status"] == "INCOMPLETE"
    assert result["visited_nodes"] == 2
    assert result["truncated"] is True


def test_rejects_invalid_graph_edges_and_duplicate_identifiers():
    with pytest.raises(ValueError, match="endpoint"):
        state(("a",), (("a", "missing"),))
    with pytest.raises(ValueError, match="duplicate"):
        state(("a", "a"))
    with pytest.raises(ValueError, match="duplicate gap_id"):
        duplicate_a = GapDefinition("same", "First", state(), state())
        duplicate_b = GapDefinition("same", "Second", state(), state())
        root = GapDefinition("root", "Root", state(), state(),
                             children=(duplicate_a, duplicate_b))
        analyze_recursive_gap(root)


def test_assurance_is_never_promoted_by_structural_analysis():
    result = analyze_recursive_gap(GapDefinition("g", "Gap", state(), state()))
    assert result["assurance"]["formal_proof"] == "NOT_ASSESSED"
    assert result["assurance"]["claim_promotion"] == "NOT_AUTHORIZED"
