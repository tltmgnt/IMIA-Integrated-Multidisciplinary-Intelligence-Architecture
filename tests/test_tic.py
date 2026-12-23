import pytest
from itertools import permutations
import random

from imia.contracts import Constraint, Edge, Node, ScientificSystem
from imia.engine import run_analysis
from imia.examples import biology_pair
from imia.tic import (
    GapWeights, analyze_topological_gaps, analyze_gap_weight_sensitivity,
    evaluate_gap_priority_weights, analyze_ordinal_annotation_agreement,
    build_gap_resolution_plan,
    simplicial_betti_numbers, persistent_homology, vietoris_rips_filtration,
    compare_persistence_diagrams, analyze_persistence_stability,
    vietoris_rips_stability_bound,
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



def test_persistent_homology_filled_triangle_has_no_h1_persistence():
    result = persistent_homology([
        (("a",), 0.0), (("b",), 0.0), (("c",), 0.0),
        (("a", "b"), 1.0), (("b", "c"), 1.0), (("a", "c"), 1.0),
        (("a", "b", "c"), 2.0),
    ])
    h1 = [item for item in result["intervals"] if item["dimension"] == 1]
    assert len(h1) == 1
    assert h1[0]["birth"] == 1.0
    assert h1[0]["death"] == 2.0
    assert h1[0]["essential"] is False


def test_persistent_homology_unfilled_triangle_has_essential_h1():
    result = persistent_homology([
        (("a",), 0.0), (("b",), 0.0), (("c",), 0.0),
        (("a", "b"), 1.0), (("b", "c"), 1.0), (("a", "c"), 1.0),
    ])
    h1 = [item for item in result["intervals"] if item["dimension"] == 1]
    assert len(h1) == 1
    assert h1[0]["birth"] == 1.0
    assert h1[0]["death"] is None
    assert h1[0]["essential"] is True


def test_persistent_homology_rejects_missing_faces_and_nonmonotone_filtration():
    with pytest.raises(ValueError, match="not closed"):
        persistent_homology([(("a",), 0.0), (("b",), 0.0), (("a", "b", "c"), 1.0)])
    with pytest.raises(ValueError, match="not monotone"):
        persistent_homology([
            (("a",), 2.0), (("b",), 0.0), (("a", "b"), 1.0),
        ])



def test_vietoris_rips_triangle_filtration_and_persistence():
    filtration = vietoris_rips_filtration(
        [(0, 0), (1, 0), (0, 1)], max_edge_length=1.5, max_dimension=2
    )
    assert filtration["simplex_count"] == 7
    assert filtration["construction"] == "vietoris_rips"
    persistence = persistent_homology(filtration["filtered_simplices"])
    h1 = [item for item in persistence["intervals"] if item["dimension"] == 1]
    assert len(h1) == 1
    assert h1[0]["death"] == pytest.approx(2 ** 0.5)


def test_vietoris_rips_respects_threshold_and_metric():
    euclidean = vietoris_rips_filtration(
        [(0, 0), (1, 1)], max_edge_length=1.5, max_dimension=1
    )
    manhattan = vietoris_rips_filtration(
        [(0, 0), (1, 1)], max_edge_length=1.5, max_dimension=1,
        metric="manhattan",
    )
    assert euclidean["simplex_count"] == 3
    assert manhattan["simplex_count"] == 2


def test_vietoris_rips_rejects_invalid_inputs_and_resource_limits():
    with pytest.raises(ValueError, match="max_points"):
        vietoris_rips_filtration([(0,), (1,)], max_edge_length=1, max_points=1)
    with pytest.raises(ValueError, match="max_simplices"):
        vietoris_rips_filtration(
            [(0,), (1,), (2,)], max_edge_length=3, max_dimension=2,
            max_simplices=3,
        )
    with pytest.raises(ValueError, match="same coordinate dimension"):
        vietoris_rips_filtration([(0,), (1, 2)], max_edge_length=1)
    with pytest.raises(ValueError, match="metric"):
        vietoris_rips_filtration([(0,)], max_edge_length=1, metric="cosine")


def test_vietoris_rips_supports_dimensions_above_three_and_full_dimension():
    points = [(0,), (1,), (2,), (3,), (4,)]
    full = vietoris_rips_filtration(
        points, max_edge_length=10, max_dimension=None,
        max_points=None, max_simplices=None, max_pairwise_distances=None,
        max_candidate_simplices=None,
    )
    assert full["max_dimension"] == 4
    assert full["dimension_truncated"] is False
    assert full["simplex_count"] == 31
    assert max(len(simplex) - 1 for simplex, _ in full["filtered_simplices"]) == 4
    assert persistent_homology(full["filtered_simplices"])["persistent_homology"] is True


def test_vietoris_rips_reports_intentional_dimension_truncation():
    result = vietoris_rips_filtration(
        [(0,), (1,), (2,), (3,)], max_edge_length=10, max_dimension=2
    )
    assert result["max_dimension"] == 2
    assert result["dimension_truncated"] is True
    assert result["computation_complete"] is True


def test_vietoris_rips_guards_pairwise_and_candidate_growth():
    with pytest.raises(ValueError, match="max_pairwise_distances"):
        vietoris_rips_filtration(
            [(0,), (1,), (2,)], max_edge_length=2,
            max_pairwise_distances=2,
        )
    with pytest.raises(ValueError, match="max_candidate_simplices"):
        vietoris_rips_filtration(
            [(0,), (1,), (2,), (3,)], max_edge_length=3,
            max_dimension=None, max_candidate_simplices=10,
        )


def test_vietoris_rips_allows_disabling_individual_resource_limits():
    result = vietoris_rips_filtration(
        [(0,), (1,), (2,), (3,)], max_edge_length=3, max_dimension=None,
        max_points=None, max_simplices=None, max_pairwise_distances=None,
        max_candidate_simplices=None,
    )
    assert result["simplex_count"] == 15
    assert all(value is None for value in result["resource_limits"].values())


def _diagram(intervals):
    return {"field": "GF(2)", "intervals": intervals, "persistent_homology": True}


def test_persistence_diagram_bottleneck_matches_finite_points_or_diagonal():
    a = _diagram([
        {"dimension": 1, "birth": 0.0, "death": 4.0, "essential": False},
    ])
    b = _diagram([
        {"dimension": 1, "birth": 1.0, "death": 5.0, "essential": False},
    ])
    result = compare_persistence_diagrams(a, b)
    assert result["distance"] == 1.0
    assert result["per_dimension"] == {"1": 1.0}
    diagonal = compare_persistence_diagrams(
        a, _diagram([{"dimension": 1, "birth": 2.0, "death": 2.0, "essential": False}])
    )
    assert diagonal["distance"] == 2.0  # the longer class must still match the diagonal


def test_persistence_diagram_essential_classes_require_essential_matches():
    a = _diagram([
        {"dimension": 0, "birth": 0.0, "death": None, "essential": True},
    ])
    b = _diagram([
        {"dimension": 0, "birth": 2.0, "death": None, "essential": True},
    ])
    assert compare_persistence_diagrams(a, b)["distance"] == 2.0
    mismatch = compare_persistence_diagrams(a, _diagram([]))
    assert mismatch["distance"] is None
    assert mismatch["distance_status"] == "infinite"


def test_persistence_diagram_uncertainty_is_explicit_and_bounded():
    a = _diagram([
        {"dimension": 1, "birth": 0.0, "death": 4.0, "essential": False},
    ])
    b = _diagram([
        {"dimension": 1, "birth": 1.0, "death": 5.0, "essential": False},
    ])
    unknown = compare_persistence_diagrams(a, b)
    assert unknown["uncertainty"]["status"] == "unknown"
    bounded = compare_persistence_diagrams(
        a, b, uncertainty_left=[0.1], uncertainty_right=[0.2]
    )
    assert bounded["uncertainty"]["status"] == "bounded"
    assert bounded["uncertainty"]["distance_lower_bound"] == pytest.approx(0.7)
    assert bounded["uncertainty"]["distance_upper_bound"] == pytest.approx(1.3)


def test_persistence_diagram_rejects_invalid_intervals_and_uncertainty():
    with pytest.raises(ValueError, match="invalid birth/death"):
        compare_persistence_diagrams(
            _diagram([{"dimension": 0, "birth": 2, "death": 1}]), _diagram([])
        )
    with pytest.raises(ValueError, match="align"):
        compare_persistence_diagrams(
            _diagram([{"dimension": 0, "birth": 0, "death": None}]),
            _diagram([]), uncertainty_left=[]
        )
    with pytest.raises(ValueError, match="non-negative"):
        compare_persistence_diagrams(
            _diagram([{"dimension": 0, "birth": 0, "death": 1}]),
            _diagram([]), uncertainty_left=[-1], uncertainty_right=[]
        )


def test_persistence_diagram_comparison_accepts_engine_outputs():
    left = persistent_homology([
        (("a",), 0.0), (("b",), 0.0), (("c",), 0.0),
        (("a", "b"), 1.0), (("b", "c"), 1.0), (("a", "c"), 1.0),
        (("a", "b", "c"), 2.0),
    ])
    right = persistent_homology([
        (("x",), 0.0), (("y",), 0.0), (("z",), 0.0),
        (("x", "y"), 1.0), (("y", "z"), 1.0), (("x", "z"), 1.0),
        (("x", "y", "z"), 2.0),
    ])
    result = compare_persistence_diagrams(left, right)
    assert result["distance"] == 0.0
    assert result["distance_status"] == "finite"



def test_persistence_stability_summarizes_perturbation_sensitivity():
    baseline = _diagram([{"dimension": 1, "birth": 0.0, "death": 4.0, "essential": False}])
    near = _diagram([{"dimension": 1, "birth": 0.2, "death": 4.1, "essential": False}])
    farther = _diagram([{"dimension": 1, "birth": 0.5, "death": 4.0, "essential": False}])
    target = _diagram([{"dimension": 1, "birth": 1.0, "death": 5.0, "essential": False}])
    result = analyze_persistence_stability(baseline, [near, farther], target_report=target)
    summary = result["reference_to_perturbation"]
    assert summary["count"] == 2
    assert summary["status"] == "finite"
    assert summary["maximum"] == pytest.approx(0.5)
    discrepancy = result["observed_target_discrepancy"]
    assert discrepancy["baseline"]["distance"] == 1.0
    assert discrepancy["absolute_shift_from_baseline"]["status"] == "finite"
    assert discrepancy["absolute_shift_from_baseline"]["maximum_absolute_shift"] == pytest.approx(0.1)
    assert result["scientific_truth_established"] is False


def test_persistence_stability_preserves_infinite_distance_and_requires_ensemble():
    baseline = _diagram([{"dimension": 0, "birth": 0.0, "death": None, "essential": True}])
    result = analyze_persistence_stability(baseline, [_diagram([])])
    assert result["reference_to_perturbation"]["infinite_count"] == 1
    assert result["reference_to_perturbation"]["status"] == "contains_infinite"
    with pytest.raises(ValueError, match="non-empty"):
        analyze_persistence_stability(baseline, [])



def _brute_force_augmented_bottleneck(left, right):
    """Independent exhaustive assignment oracle for tiny finite diagrams."""
    n, m = len(left), len(right)
    size = n + m
    if size == 0:
        return 0.0
    infinity = float("inf")
    costs = [[infinity] * size for _ in range(size)]
    for i, (a_birth, a_death) in enumerate(left):
        for j, (b_birth, b_death) in enumerate(right):
            costs[i][j] = max(abs(a_birth - b_birth), abs(a_death - b_death))
        costs[i][m + i] = (a_death - a_birth) / 2.0
    for j, (b_birth, b_death) in enumerate(right):
        costs[n + j][j] = (b_death - b_birth) / 2.0
        for i in range(n):
            costs[n + j][m + i] = 0.0
    best = infinity
    for assignment in permutations(range(size)):
        worst = max(costs[row][column] for row, column in enumerate(assignment))
        best = min(best, worst)
    return best


def test_bottleneck_distance_matches_exhaustive_reference_assignments():
    cases = [
        ([(0.0, 4.0)], [(1.0, 5.0)]),
        ([(0.0, 5.0), (2.0, 3.0)], [(0.5, 4.5)]),
        ([(0.0, 2.0), (3.0, 8.0)], [(1.0, 4.0), (4.0, 7.0)]),
        ([], [(0.0, 6.0), (2.0, 4.0)]),
        ([(0.0, 2.0)], []),
        ([(0.0, 4.0), (1.0, 5.0)], [(0.0, 4.0), (1.0, 5.0)]),
    ]
    for left, right in cases:
        left_report = _diagram([
            {"dimension": 1, "birth": birth, "death": death, "essential": False}
            for birth, death in left
        ])
        right_report = _diagram([
            {"dimension": 1, "birth": birth, "death": death, "essential": False}
            for birth, death in right
        ])
        actual = compare_persistence_diagrams(left_report, right_report)["distance"]
        expected = _brute_force_augmented_bottleneck(left, right)
        assert actual == pytest.approx(expected)


def test_vietoris_rips_persistence_respects_coordinate_perturbation_bound():
    points = [(0.0, 0.0), (1.0, 0.0), (0.0, 1.0), (1.0, 1.0)]
    epsilon = 0.04
    perturbed = [(x + dx, y) for (x, y), dx in zip(
        points, [epsilon, -epsilon, epsilon, -epsilon]
    )]
    base_filtration = vietoris_rips_filtration(
        points, max_edge_length=10.0, max_dimension=None
    )
    perturbed_filtration = vietoris_rips_filtration(
        perturbed, max_edge_length=10.0, max_dimension=None
    )
    base_diagram = persistent_homology(base_filtration["filtered_simplices"])
    perturbed_diagram = persistent_homology(perturbed_filtration["filtered_simplices"])
    distance = compare_persistence_diagrams(base_diagram, perturbed_diagram)["distance"]
    # Each point moves by at most epsilon, so every pairwise distance and
    # simplex entry time changes by at most 2*epsilon (reverse triangle inequality).
    assert distance <= 2.0 * epsilon + 1e-10



def test_bottleneck_distance_matches_exhaustive_oracle_on_seeded_random_diagrams():
    rng = random.Random(20261223)
    for _ in range(120):
        left = []
        right = []
        for diagram in (left, right):
            count = rng.randint(0, 3)
            for _ in range(count):
                birth = float(rng.randint(0, 5))
                death = birth + float(rng.randint(0, 5))
                diagram.append((birth, death))

        left_report = _diagram([
            {"dimension": 1, "birth": birth, "death": death, "essential": False}
            for birth, death in left
        ])
        right_report = _diagram([
            {"dimension": 1, "birth": birth, "death": death, "essential": False}
            for birth, death in right
        ])
        actual = compare_persistence_diagrams(left_report, right_report)["distance"]
        expected = _brute_force_augmented_bottleneck(left, right)
        assert actual == pytest.approx(expected), (left, right)



def test_vietoris_rips_stability_bound_reports_theorem_assumptions():
    points = [(0.0, 0.0), (1.0, 0.0), (0.0, 1.0)]
    moved = [(0.03, 0.0), (1.0, 0.04), (0.0, 0.91)]
    report = vietoris_rips_stability_bound(points, moved)
    assert report["maximum_paired_displacement_epsilon"] == pytest.approx(0.09)
    assert report["bottleneck_distance_upper_bound"] == pytest.approx(0.18)
    assert report["bound_status"] == "theoretical"
    assert report["persistence_diagrams_computed"] is False
    assert any("without edge-threshold" in item for item in report["assumptions"])


@pytest.mark.parametrize("left,right", [
    ([], []),
    ([(0.0,)], [(0.0,), (1.0,)]),
    ([(0.0, 1.0)], [(0.0,)]),
    ([(0.0, 1.0)], [(0.0, float("nan"))]),
    ([(0.0, 1.0), (1.0,)], [(0.0, 1.0), (1.0, 2.0)]),
])
def test_vietoris_rips_stability_bound_rejects_invalid_cloud_pairs(left, right):
    with pytest.raises(ValueError):
        vietoris_rips_stability_bound(left, right)



def test_vietoris_rips_four_dimensional_simplex_matches_analytic_reference():
    # Five vertices in R^4: the origin and the four standard basis vectors.
    # Origin-to-basis distances are 1; basis-to-basis distances are sqrt(2).
    points = [
        (0.0, 0.0, 0.0, 0.0),
        (1.0, 0.0, 0.0, 0.0),
        (0.0, 1.0, 0.0, 0.0),
        (0.0, 0.0, 1.0, 0.0),
        (0.0, 0.0, 0.0, 1.0),
    ]
    report = vietoris_rips_filtration(
        points, max_edge_length=2.0, max_dimension=None
    )

    # The largest pairwise distance is sqrt(2), so the full Rips complex
    # contains every non-empty subset: a 4-simplex with 31 faces.
    assert report["max_dimension"] == 4
    assert report["dimension_truncated"] is False
    assert report["candidate_simplex_count"] == 31
    assert report["simplex_count"] == 31
    assert report["computation_complete"] is True
    counts = {}
    for simplex, _ in report["filtered_simplices"]:
        counts[len(simplex) - 1] = counts.get(len(simplex) - 1, 0) + 1
    assert counts == {0: 5, 1: 10, 2: 10, 3: 5, 4: 1}

    # At scale 1 the complex is a four-edge star, hence connected and acyclic.
    scale_one = [
        simplex for simplex, value in report["filtered_simplices"]
        if value <= 1.0
    ]
    assert simplicial_betti_numbers(scale_one)["betti_numbers"] == {"0": 1}

    persistence = persistent_homology(report["filtered_simplices"])
    h0 = [item for item in persistence["intervals"] if item["dimension"] == 0]
    higher = [item for item in persistence["intervals"] if item["dimension"] > 0]
    assert len(h0) == 5
    assert sum(item["death"] == pytest.approx(1.0) for item in h0) == 4
    assert sum(item["essential"] for item in h0) == 1
    # Simultaneous higher-dimensional simplex births/deaths can produce
    # zero-length intervals under the deterministic tie ordering; none may
    # have positive persistence or be essential.
    assert all(
        item["death"] == pytest.approx(item["birth"]) and not item["essential"]
        for item in higher
    )
    assert persistence["simplex_count"] == 31



def test_gap_weight_sensitivity_reports_rank_changes_across_scenarios():
    gap_report = {
        "metric": "imia_tic_gap_severity_v1",
        "gaps": [
            {
                "id": "gap:topology", "kind": "missing_node",
                "evidence": {"status": "linked"},
                "uncertainty": {"status": "provided", "value": 0.0},
                "dependency_impact": {"status": "provided", "value": 0.0},
            },
            {
                "id": "gap:constraint", "kind": "constraint_mismatch",
                "evidence": {"status": "unknown"},
                "uncertainty": {"status": "unknown", "value": None},
                "dependency_impact": {"status": "unknown", "value": None},
            },
        ],
    }
    topology_first = GapWeights(
        topology=1.0, constraints=0.0, evidence_deficiency=0.0,
        uncertainty=0.0, dependency_impact=0.0,
    )
    constraint_first = GapWeights(
        topology=0.0, constraints=1.0, evidence_deficiency=0.0,
        uncertainty=0.0, dependency_impact=0.0,
    )
    report = analyze_gap_weight_sensitivity(
        gap_report, [topology_first, constraint_first]
    )
    assert report["analysis"] == "imia_tic_gsi_weight_sensitivity_v1"
    assert report["weights_calibrated"] is False
    assert report["scenarios"][0]["ranking"][0]["gap_id"] == "gap:topology"
    assert report["scenarios"][1]["ranking"][0]["gap_id"] == "gap:constraint"
    assert report["per_gap_sensitivity"]["gap:topology"]["rank_range"] == 1
    assert report["per_gap_sensitivity"]["gap:constraint"]["rank_range"] == 1


@pytest.mark.parametrize("scenarios", [[], [object()], "not-a-sequence"])
def test_gap_weight_sensitivity_rejects_invalid_scenarios(scenarios):
    with pytest.raises(ValueError):
        analyze_gap_weight_sensitivity(
            {"metric": "imia_tic_gap_severity_v1", "gaps": []}, scenarios
        )


def test_gap_weight_sensitivity_rejects_duplicate_or_malformed_gap_records():
    duplicate = {
        "metric": "imia_tic_gap_severity_v1",
        "gaps": [
            {"id": "same", "kind": "missing_node"},
            {"id": "same", "kind": "missing_edge"},
        ],
    }
    with pytest.raises(ValueError):
        analyze_gap_weight_sensitivity(duplicate, [GapWeights()])



def test_contradictory_evidence_does_not_reduce_gsi_evidence_deficiency():
    observed, target = systems()
    initial = analyze_topological_gaps(observed, target)
    gap_ids = [gap["id"] for gap in initial["gaps"]]
    report = analyze_topological_gaps(
        observed,
        target,
        evidence_refs={gap_id: ["source:support"] for gap_id in gap_ids},
        contradictory_evidence_refs={
            gap_id: ["source:contradiction"] for gap_id in gap_ids
        },
    )
    assert report["coverage"]["contradictory"] == len(gap_ids)
    assert report["components"]["evidence_deficiency"] == 1.0


def _evaluation_case(case_id, domain, split, priorities):
    gaps = []
    for gap_id, kind in [
        ("topology", "missing_node"),
        ("constraint", "constraint_mismatch"),
        ("evidence", "unexpected_edge"),
    ]:
        gaps.append({
            "id": gap_id, "kind": kind,
            "evidence": {"status": "unknown"},
            "uncertainty": {"status": "provided", "value": 0.0},
            "dependency_impact": {"status": "provided", "value": 0.0},
        })
    return {
        "case_id": case_id, "domain": domain, "split": split,
        "gap_report": {"metric": "imia_tic_gap_severity_v1", "gaps": gaps},
        "human_priorities": priorities,
    }


def test_gap_priority_evaluation_scores_only_heldout_test_and_reports_domains():
    cases = [
        _evaluation_case("train-1", "biology", "train",
                         {"topology": 3, "constraint": 2, "evidence": 1}),
        _evaluation_case("validation-1", "physics", "validation",
                         {"topology": 1, "constraint": 3, "evidence": 2}),
        _evaluation_case("test-bio", "biology", "test",
                         {"topology": 3, "constraint": 2, "evidence": 1}),
        _evaluation_case("test-physics", "physics", "test",
                         {"topology": 1, "constraint": 3, "evidence": 2}),
    ]
    topology = GapWeights(
        topology=1.0, constraints=0.0, evidence_deficiency=0.0,
        uncertainty=0.0, dependency_impact=0.0,
    )
    report = evaluate_gap_priority_weights(cases, [topology], top_k=1)
    assert report["evaluation_split"] == "test"
    assert report["split_case_counts"] == {"train": 1, "validation": 1, "test": 2}
    result = report["scenarios"][0]
    assert result["summary"]["case_count"] == 2
    assert set(result["by_domain"]) == {"biology", "physics"}
    assert result["cases"][0]["spearman_rho"] is not None
    assert report["protocol"]["candidate_weights_fitted"] is False
    assert report["weights_calibrated"] is False


def test_gap_priority_evaluation_marks_constant_rank_correlation_undefined():
    cases = [
        _evaluation_case("train", "math", "train",
                         {"topology": 1, "constraint": 2, "evidence": 3}),
        _evaluation_case("validation", "math", "validation",
                         {"topology": 1, "constraint": 2, "evidence": 3}),
        _evaluation_case("test", "math", "test",
                         {"topology": 3, "constraint": 3, "evidence": 3}),
    ]
    equal = GapWeights(
        topology=0.2, constraints=0.2, evidence_deficiency=0.2,
        uncertainty=0.2, dependency_impact=0.2,
    )
    result = evaluate_gap_priority_weights(cases, [equal])
    row = result["scenarios"][0]["cases"][0]
    assert row["spearman_rho"] is None
    assert result["scenarios"][0]["summary"]["spearman_undefined_case_count"] == 1


@pytest.mark.parametrize("mutate", [
    lambda cases: cases.append(cases[0].copy()),
    lambda cases: cases[0].update({"split": "other"}),
    lambda cases: cases[0].update({"human_priorities": {"topology": float("nan")}}),
    lambda cases: cases[0].update({"human_priorities": {"topology": 1}}),
])
def test_gap_priority_evaluation_rejects_leakage_and_invalid_labels(mutate):
    cases = [
        _evaluation_case("train", "chemistry", "train",
                         {"topology": 1, "constraint": 2, "evidence": 3}),
        _evaluation_case("validation", "chemistry", "validation",
                         {"topology": 1, "constraint": 2, "evidence": 3}),
        _evaluation_case("test", "chemistry", "test",
                         {"topology": 1, "constraint": 2, "evidence": 3}),
    ]
    mutate(cases)
    with pytest.raises(ValueError):
        evaluate_gap_priority_weights(cases, [GapWeights()])


def test_gap_priority_evaluation_does_not_allow_training_split_as_evaluation():
    cases = [
        _evaluation_case("train", "engineering", "train",
                         {"topology": 1, "constraint": 2, "evidence": 3}),
        _evaluation_case("validation", "engineering", "validation",
                         {"topology": 1, "constraint": 2, "evidence": 3}),
        _evaluation_case("test", "engineering", "test",
                         {"topology": 1, "constraint": 2, "evidence": 3}),
    ]
    with pytest.raises(ValueError, match="validation.*test"):
        evaluate_gap_priority_weights(cases, [GapWeights()], evaluation_split="train")



def _annotation(item_id, domain, annotator_id, rating, rubric="gap-urgency-v1"):
    return {
        "item_id": item_id, "domain": domain, "annotator_id": annotator_id,
        "rubric_version": rubric, "rating": rating,
    }


def test_ordinal_annotation_agreement_perfect_agreement_and_domain_breakdown():
    annotations = [
        _annotation("b1", "biology", "r1", 1),
        _annotation("b1", "biology", "r2", 1),
        _annotation("b2", "biology", "r1", 5),
        _annotation("b2", "biology", "r2", 5),
        _annotation("p1", "physics", "r1", 2),
        _annotation("p1", "physics", "r2", 2),
    ]
    report = analyze_ordinal_annotation_agreement(annotations)
    assert report["metric"] == "imia_quadratic_ordinal_krippendorff_alpha_v1"
    assert report["overall"]["alpha"] == pytest.approx(1.0)
    assert report["by_domain"]["biology"]["alpha"] == pytest.approx(1.0)
    assert report["by_domain"]["physics"]["alpha"] is None
    assert report["raw_annotations_preserved"] is True
    assert report["adjudication_replaces_raw_ratings"] is False


def test_ordinal_annotation_agreement_reports_negative_alpha_and_undefined_case():
    annotations = [
        _annotation("x1", "chemistry", "r1", 1),
        _annotation("x1", "chemistry", "r2", 5),
        _annotation("x2", "chemistry", "r1", 1),
        _annotation("x2", "chemistry", "r2", 5),
    ]
    report = analyze_ordinal_annotation_agreement(annotations)
    assert report["overall"]["alpha"] == pytest.approx(-0.5)

    unanimous = [
        _annotation("u1", "math", "r1", 3),
        _annotation("u1", "math", "r2", 3),
    ]
    undefined = analyze_ordinal_annotation_agreement(unanimous)["overall"]
    assert undefined["alpha"] is None
    assert undefined["status"] == "undefined_zero_expected_disagreement"


@pytest.mark.parametrize("annotations", [
    [_annotation("x", "bio", "r1", 1), _annotation("x", "bio", "r1", 2)],
    [_annotation("x", "bio", "r1", 1)],
    [_annotation("x", "bio", "r1", True), _annotation("x", "bio", "r2", 2)],
    [_annotation("x", "bio", "r1", 0), _annotation("x", "bio", "r2", 2)],
    [_annotation("x", "bio", "r1", 1, "v1"), _annotation("x", "bio", "r2", 2, "v2")],
    [_annotation("x", "bio", "r1", 1), _annotation("x", "physics", "r2", 2)],
])
def test_ordinal_annotation_agreement_rejects_invalid_panels(annotations):
    with pytest.raises(ValueError):
        analyze_ordinal_annotation_agreement(annotations)
