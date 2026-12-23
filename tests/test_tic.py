import pytest

from imia.contracts import Constraint, Edge, Node, ScientificSystem
from imia.engine import run_analysis
from imia.examples import biology_pair
from imia.tic import (
    GapWeights, analyze_topological_gaps, build_gap_resolution_plan,
    simplicial_betti_numbers,
)


def systems():
    observed = ScientificSystem(
        "observed", "Observed", "synthetic",
        nodes=[Node("a", "A"), Node("b", "B")],
        edges=[Edge("a", "b", "relates")],
        constraints=[Constraint("c1", "must be connected", "unknown")],
    )
    target = ScientificSystem(
        "target", "Target", "synthetic",
        nodes=[Node("a", "A"), Node("b", "B"), Node("c", "C")],
        edges=[Edge("a", "b", "relates"), Edge("b", "c", "relates")],
        constraints=[Constraint("c1", "must be connected", "satisfied")],
    )
    return observed, target


def test_tic_scores_missing_node_edge_and_constraint():
    observed, target = systems()
    report = analyze_topological_gaps(observed, target)
    assert report["metric"] == "imia_tic_gap_severity_v1"
    assert report["score"] > 0
    assert {g["kind"] for g in report["gaps"]} == {
        "missing_node", "missing_edge", "constraint_mismatch"
    }
    assert report["scientific_truth_established"] is False
    assert report["coverage"]["evidence_unknown"] == 3


def test_tic_evidence_and_uncertainty_are_explicit():
    observed, target = systems()
    first = analyze_topological_gaps(observed, target)
    gid = first["gaps"][0]["id"]
    report = analyze_topological_gaps(
        observed, target, evidence_refs={gid: ["dataset:1"]},
        contradictory_evidence_refs={gid: ["paper:2"]},
        uncertainty={gid: 0.25}, dependency_impact={gid: 0.75},
    )
    gap = next(g for g in report["gaps"] if g["id"] == gid)
    assert gap["evidence"]["status"] == "contradictory"
    assert gap["uncertainty"]["value"] == 0.25
    assert gap["dependency_impact"]["value"] == 0.75


def test_weights_must_sum_to_one():
    with pytest.raises(ValueError):
        GapWeights(topology=0.5)


def test_resolution_plan_does_not_execute_or_promote():
    observed, target = systems()
    plan = build_gap_resolution_plan(analyze_topological_gaps(observed, target))
    assert len(plan["tasks"]) == 3
    assert plan["experiments_executed"] is False
    assert plan["claims_promoted"] is False


def test_betti_numbers_for_filled_triangle():
    result = simplicial_betti_numbers([
        ("a",), ("b",), ("c",), ("a", "b"), ("b", "c"),
        ("a", "c"), ("a", "b", "c"),
    ])
    assert result["betti_numbers"] == {"0": 1}
    assert result["persistent_homology"] is False


def test_betti_numbers_for_cycle():
    result = simplicial_betti_numbers([
        ("a",), ("b",), ("c",), ("a", "b"), ("b", "c"), ("a", "c"),
    ])
    assert result["betti_numbers"] == {"0": 1, "1": 1}


def test_simplicial_complex_requires_face_closure():
    with pytest.raises(ValueError, match="not closed"):
        simplicial_betti_numbers([("a",), ("b",), ("a", "b", "c")])


def test_end_to_end_engine_exposes_tic_and_resolution_plan():
    observed, target = biology_pair()
    report = run_analysis(observed, target)
    assert report["topological_intelligence"]["metric"] == "imia_tic_gap_severity_v1"
    assert report["gap_resolution_plan"]["experiments_executed"] is False
    assert report["gap_resolution_plan"]["claims_promoted"] is False
