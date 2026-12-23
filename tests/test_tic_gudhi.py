"""Optional independent cross-checks against GUDHI (test extra only)."""
import math

import pytest

gudhi = pytest.importorskip("gudhi", reason="install the topology-test extra to run GUDHI checks")

from imia.tic import persistent_homology, vietoris_rips_filtration


def _positive_intervals(intervals):
    """Discard zero-length bars, whose pairing can depend on tie ordering."""
    result = []
    for dimension, (birth, death) in intervals:
        if math.isinf(death) or death - birth > 1e-9:
            result.append((
                dimension, float(birth),
                None if math.isinf(death) else float(death),
            ))
    return sorted(
        result,
        key=lambda item: (
            item[0], item[1], math.inf if item[2] is None else item[2]
        ),
    )


@pytest.mark.parametrize(
    "points,max_dimension",
    [
        (
            [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)],
            2,
        ),
        (
            [
                (0.0, 0.0, 0.0, 0.0),
                (1.0, 0.0, 0.0, 0.0),
                (0.0, 1.0, 0.0, 0.0),
                (0.0, 0.0, 1.0, 0.0),
                (0.0, 0.0, 0.0, 1.0),
            ],
            None,
        ),
    ],
    ids=["square-with-h1", "four-dimensional-simplex"],
)
def test_rips_filtration_and_positive_persistence_match_gudhi(
    points, max_dimension
):
    maximum_edge = 2.0
    ours = vietoris_rips_filtration(
        points, max_edge_length=maximum_edge, max_dimension=max_dimension
    )
    reference = gudhi.RipsComplex(
        points=points, max_edge_length=maximum_edge
    ).create_simplex_tree(
        max_dimension=(
            len(points) - 1 if max_dimension is None else max_dimension
        )
    )

    ours_filtration = {
        tuple(sorted(int(vertex) for vertex in simplex)): value
        for simplex, value in ours["filtered_simplices"]
    }
    gudhi_filtration = {
        tuple(sorted(simplex)): value
        for simplex, value in reference.get_filtration()
    }
    assert ours_filtration.keys() == gudhi_filtration.keys()
    for simplex, value in ours_filtration.items():
        assert value == pytest.approx(gudhi_filtration[simplex], abs=1e-10)

    ours_diagram = persistent_homology(ours["filtered_simplices"])
    gudhi_diagram = reference.persistence(
        homology_coeff_field=2, min_persistence=1e-9
    )
    ours_positive = _positive_intervals([
        (
            item["dimension"],
            (
                item["birth"],
                math.inf if item["death"] is None else item["death"],
            ),
        )
        for item in ours_diagram["intervals"]
    ])
    # A dimension-truncated complex has no cofaces above its top dimension.
    # Its top-dimensional classes therefore appear essential in our raw
    # boundary reduction, while GUDHI omits that dimension from persistence.
    # Compare only dimensions with a possible killing coface.
    comparison_dimension = (
        max_dimension if max_dimension is not None else len(points) - 1
    )
    ours_positive = [
        interval for interval in ours_positive
        if interval[0] < comparison_dimension
    ]
    gudhi_positive = _positive_intervals(gudhi_diagram)
    assert len(ours_positive) == len(gudhi_positive)
    for actual, expected in zip(ours_positive, gudhi_positive):
        assert actual[0] == expected[0]
        assert actual[1] == pytest.approx(expected[1], abs=1e-10)
        if actual[2] is None or expected[2] is None:
            assert actual[2] is expected[2]
        else:
            assert actual[2] == pytest.approx(expected[2], abs=1e-10)

    if len(points) == 4:
        h1 = [item for item in ours_positive if item[0] == 1]
        assert len(h1) == 1
        assert h1[0][1] == pytest.approx(1.0)
        assert h1[0][2] == pytest.approx(math.sqrt(2.0))



def _assert_cloud_matches_gudhi(points, *, max_dimension, maximum_edge):
    """Compare the complete finite filtration and positive bars to GUDHI."""
    ours = vietoris_rips_filtration(
        points, max_edge_length=maximum_edge, max_dimension=max_dimension
    )
    reference = gudhi.RipsComplex(
        points=points, max_edge_length=maximum_edge
    ).create_simplex_tree(max_dimension=max_dimension)
    ours_filtration = {
        tuple(sorted(int(vertex) for vertex in simplex)): value
        for simplex, value in ours["filtered_simplices"]
    }
    gudhi_filtration = {
        tuple(sorted(simplex)): value
        for simplex, value in reference.get_filtration()
    }
    assert ours_filtration.keys() == gudhi_filtration.keys()
    for simplex, value in ours_filtration.items():
        assert value == pytest.approx(gudhi_filtration[simplex], abs=1e-10)

    ours_report = persistent_homology(ours["filtered_simplices"])
    # GUDHI omits the highest dimension actually present in the simplex tree,
    # which can be lower than the requested truncation when the edge cutoff
    # prevents any simplices of that dimension from entering the filtration.
    realized_max_dimension = max(
        len(simplex) - 1 for simplex, _ in ours["filtered_simplices"]
    )
    ours_bars = _positive_intervals([
        (item["dimension"], (
            item["birth"], math.inf if item["death"] is None else item["death"]
        ))
        for item in ours_report["intervals"]
        if item["dimension"] < realized_max_dimension
    ])
    gudhi_bars = _positive_intervals(reference.persistence(
        homology_coeff_field=2, min_persistence=1e-9
    ))
    assert len(ours_bars) == len(gudhi_bars)
    for actual, expected in zip(ours_bars, gudhi_bars):
        assert actual[0] == expected[0]
        assert actual[1] == pytest.approx(expected[1], abs=1e-10)
        if actual[2] is None or expected[2] is None:
            assert actual[2] is expected[2]
        else:
            assert actual[2] == pytest.approx(expected[2], abs=1e-10)


def test_gudhi_cross_check_on_seeded_randomized_point_clouds():
    """Exercise varied small clouds reproducibly without unbounded complexes."""
    import random

    rng = random.Random(20261223)
    for case in range(24):
        point_count = 3 + (case % 4)
        coordinate_dimension = 2 + (case % 2)
        # A small rational grid intentionally creates ties as well as generic
        # configurations, making filtration-order edge cases reproducible.
        points = [
            tuple(rng.randint(-4, 4) / 2.0 for _ in range(coordinate_dimension))
            for _ in range(point_count)
        ]
        _assert_cloud_matches_gudhi(
            points, max_dimension=2, maximum_edge=10.0
        )


@pytest.mark.parametrize(
    "points,maximum_edge",
    [
        # Coincident vertices create zero-length edges and tied simplex births.
        ([(0.0, 0.0), (0.0, 0.0), (1.0, 0.0), (0.0, 1.0)], 2.0),
        # Collinearity creates repeated distances and degenerate geometric
        # configurations while the abstract Rips complex remains well-defined.
        ([(-1.0, 0.0), (0.0, 0.0), (1.0, 0.0), (2.0, 0.0)], 3.0),
        # The cutoff is exactly the square's side length: diagonal edges are
        # excluded, so the resulting truncated filtration retains a 1-cycle.
        ([(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], 1.0),
        # Symmetry produces tied edge and triangle filtration values.
        ([(-1.0, 0.0), (0.0, 1.0), (1.0, 0.0), (0.0, -1.0)], 2.0),
    ],
    ids=["duplicate-points", "collinear", "exact-threshold", "symmetric-ties"],
)
def test_gudhi_cross_check_adversarial_euclidean_clouds(points, maximum_edge):
    _assert_cloud_matches_gudhi(
        points, max_dimension=2, maximum_edge=maximum_edge
    )
