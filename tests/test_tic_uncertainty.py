import pytest

from imia.point_cloud_uncertainty import PointCloudUncertainty, SCHEMA
from imia.tic_uncertainty import (
    classify_rips_edges,
    euclidean_distance_bounds,
    vietoris_rips_edge_bounds,
)


def _contract(bounds):
    return PointCloudUncertainty.from_dict({
        "schema": SCHEMA,
        "point_count": 3,
        "coordinate_dimension": 2,
        "coordinate_unit": "m",
        "coordinate_error_bounds": bounds,
    })


def test_euclidean_distance_bounds_are_conservative_and_deterministic():
    result = euclidean_distance_bounds((0, 0), (3, 4), (0.1, 0.2), (0.1, 0.2))
    assert result["estimate"] == pytest.approx(5)
    radius = 2 * (0.1**2 + 0.2**2) ** 0.5
    assert result["lower"] == pytest.approx(5 - radius)
    assert result["upper"] == pytest.approx(5 + radius)
    assert result["bound_type"] == "deterministic_absolute"


def test_identical_points_have_nonnegative_lower_distance():
    result = euclidean_distance_bounds((1, 1), (1, 1), (0.5, 0.5), (0.5, 0.5))
    assert result["lower"] == 0
    assert result["upper"] > 0


def test_rips_edge_bounds_and_threshold_classification():
    result = vietoris_rips_edge_bounds(
        [(0, 0), (1, 0), (4, 0)],
        _contract([[0, 0], [0.1, 0.1], [0.1, 0.1]]),
    )
    assert result["status"] == "bounded"
    assert result["edge_count"] == 3
    classified = classify_rips_edges(result, 1.2)
    assert [0, 1] in classified["definitely_present"]
    assert [0, 2] in classified["absent"]
    assert classified["possibly_present"] == []


def test_unknown_coordinate_bounds_do_not_become_zero():
    result = vietoris_rips_edge_bounds(
        [(0, 0), (1, 0), (2, 0)],
        _contract(None),
    )
    assert result["status"] == "unknown"
    assert result["edges"] is None
    classified = classify_rips_edges(result, 1.0)
    assert classified["status"] == "unknown"
    assert classified["definitely_present"] is None


@pytest.mark.parametrize("points", [
    [(0, 0), (float("inf"), 1), (2, 2)],
    [(0, 0), (1,), (2, 2)],
    [(0, 0), (True, 1), (2, 2)],
])
def test_rejects_invalid_point_clouds(points):
    with pytest.raises(ValueError):
        vietoris_rips_edge_bounds(points, _contract([[0, 0], [0, 0], [0, 0]]))


@pytest.mark.parametrize("bounds", [
    ((0, 0), (0, -1)),
    ((0, 0), (0, float("nan"))),
    ((0, 0), (0, True)),
    ((0, 0), (0,)),
])
def test_rejects_invalid_distance_bounds(bounds):
    with pytest.raises(ValueError):
        euclidean_distance_bounds((0, 0), (1, 1), *bounds)


def test_rejects_invalid_threshold():
    result = vietoris_rips_edge_bounds(
        [(0, 0), (1, 0), (2, 0)],
        _contract([[0, 0], [0, 0], [0, 0]]),
    )
    with pytest.raises(ValueError):
        classify_rips_edges(result, float("nan"))
