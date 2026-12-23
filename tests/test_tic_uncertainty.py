import pytest

from imia.point_cloud_uncertainty import SCHEMA, PointCloudUncertainty
from imia.tic_uncertainty import (
    bootstrap_vietoris_rips_persistence,
    classify_rips_edges,
    euclidean_distance_bounds,
    vietoris_rips_edge_bounds,
    vietoris_rips_persistence_stability_bound,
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


def test_randomized_perturbations_stay_inside_analytic_distance_bounds():
    import random

    rng = random.Random(20261223)
    for dimension in range(1, 5):
        for _ in range(20):
            a = [rng.uniform(-5, 5) for _ in range(dimension)]
            b = [rng.uniform(-5, 5) for _ in range(dimension)]
            ea = [rng.uniform(0, 0.5) for _ in range(dimension)]
            eb = [rng.uniform(0, 0.5) for _ in range(dimension)]
            interval = euclidean_distance_bounds(a, b, ea, eb)
            for _ in range(25):
                perturbed_a = [
                    value + rng.uniform(-error, error)
                    for value, error in zip(a, ea)
                ]
                perturbed_b = [
                    value + rng.uniform(-error, error)
                    for value, error in zip(b, eb)
                ]
                actual = sum(
                    (x - y) ** 2 for x, y in zip(perturbed_a, perturbed_b)
                ) ** 0.5
                assert interval["lower"] - 1e-12 <= actual <= interval["upper"] + 1e-12


def test_randomized_rips_edge_classification_is_consistent_with_sampled_clouds():
    import random

    rng = random.Random(421)
    points = [(0.0, 0.0), (1.0, 0.0), (2.0, 0.0)]
    bounds = [[0.1, 0.1], [0.1, 0.1], [0.1, 0.1]]
    uncertainty = _contract(bounds)
    result = vietoris_rips_edge_bounds(points, uncertainty)
    threshold = 1.25
    classification = classify_rips_edges(result, threshold)
    definite = {tuple(edge) for edge in classification["definitely_present"]}
    possible = {tuple(edge) for edge in classification["possibly_present"]}
    absent = {tuple(edge) for edge in classification["absent"]}
    for _ in range(100):
        perturbed = [
            tuple(x + rng.uniform(-e, e) for x, e in zip(point, error))
            for point, error in zip(points, bounds)
        ]
        for i in range(len(points)):
            for j in range(i + 1, len(points)):
                distance = sum(
                    (x - y) ** 2 for x, y in zip(perturbed[i], perturbed[j])
                ) ** 0.5
                edge = (i, j)
                if edge in definite:
                    assert distance <= threshold
                elif edge in absent:
                    assert distance > threshold
                else:
                    assert edge in possible


def test_full_rips_persistence_stability_bound_uses_max_point_radius():
    result = vietoris_rips_persistence_stability_bound(
        [(0, 0), (1, 0), (2, 0)],
        _contract([[0.3, 0.4], [0.1, 0.2], [0.0, 0.0]]),
        complete_filtration=True,
    )
    assert result["status"] == "bounded"
    assert result["point_displacement_upper_bound"] == pytest.approx(0.5)
    assert result["pairwise_distance_change_upper_bound"] == pytest.approx(1.0)
    assert result["bottleneck_upper_bound"] == pytest.approx(1.0)
    assert result["statistical_confidence"] is None


def test_persistence_stability_bound_preserves_unknown_uncertainty():
    result = vietoris_rips_persistence_stability_bound(
        [(0, 0), (1, 0), (2, 0)], _contract(None), complete_filtration=True
    )
    assert result["status"] == "unknown"
    assert result["bottleneck_upper_bound"] is None


def test_persistence_stability_bound_rejects_finite_cutoff():
    with pytest.raises(ValueError, match="full, untruncated"):
        vietoris_rips_persistence_stability_bound(
            [(0, 0), (1, 0), (2, 0)],
            _contract([[0, 0], [0, 0], [0, 0]]),
            complete_filtration=False,
        )


def _iid_sampling_contract(points, **updates):
    record = {
        "schema": SCHEMA,
        "point_count": len(points),
        "coordinate_dimension": len(points[0]),
        "coordinate_unit": "m",
        "coordinate_error_bounds": None,
        "sampling_design": "probability",
        "sampling_scheme": "simple_random_with_replacement",
        "missingness": "none",
        "dependence": "independent",
    }
    record.update(updates)
    return PointCloudUncertainty.from_dict(record)


def test_iid_bootstrap_is_seeded_and_retains_resample_indices():
    points = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    contract = _iid_sampling_contract(points)
    first = bootstrap_vietoris_rips_persistence(points, contract, replicates=20, seed=77)
    second = bootstrap_vietoris_rips_persistence(points, contract, replicates=20, seed=77)
    assert first["analysis"] == "imia_rips_persistence_iid_bootstrap_v1"
    assert first["resamples"] == second["resamples"]
    assert len(first["resamples"]) == 20
    assert all(len(item["sample_indices"]) == len(points) for item in first["resamples"])
    assert all(
        0 <= index < len(points)
        for item in first["resamples"]
        for index in item["sample_indices"]
    )
    assert first["statistical_confidence_interval"] is None
    report = first["uncertainty_reporting"]
    assert report["schema"] == "imia.sampling-uncertainty-report.v1"
    assert report["inferential_status"] == "not_established"
    assert report["confidence_interval"] is None
    assert report["coverage_evidence"] is None
    assert report["descriptive_summary"]["finite_replicate_count"] + report["descriptive_summary"]["infinite_replicate_count"] == 20
    assert first["distance_summary"]["finite_count"] + first["distance_summary"]["infinite_count"] == 20


def test_iid_bootstrap_rejects_unsupported_sampling_designs():
    points = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0)]
    base = {
        "schema": SCHEMA, "point_count": 3, "coordinate_dimension": 2,
        "coordinate_unit": "m", "coordinate_error_bounds": None,
        "sampling_design": "probability", "sampling_scheme": "simple_random_with_replacement",
        "missingness": "none", "dependence": "independent",
    }
    for updates, message in [
        ({"sampling_design": "convenience"}, "sampling_design"),
        ({"sampling_scheme": "stratified"}, "sampling_scheme"),
        ({"dependence": "clustered", "dependence_description": "site clusters"}, "dependence"),
        ({"missingness": "known", "missingness_description": "one sensor dropout"}, "missingness"),
    ]:
        contract = PointCloudUncertainty.from_dict({**base, **updates})
        with pytest.raises(ValueError, match=message):
            bootstrap_vietoris_rips_persistence(points, contract, replicates=3, seed=1)


def test_iid_bootstrap_validates_replicates_seed_and_sample_size():
    points = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0)]
    contract = _iid_sampling_contract(points)
    with pytest.raises(ValueError, match="replicates"):
        bootstrap_vietoris_rips_persistence(points, contract, replicates=1, seed=1)
    with pytest.raises(ValueError, match="seed"):
        bootstrap_vietoris_rips_persistence(points, contract, replicates=3, seed=-1)
    one_point = [(0.0,)]
    with pytest.raises(ValueError, match="at least two"):
        bootstrap_vietoris_rips_persistence(
            one_point, _iid_sampling_contract(one_point), replicates=3, seed=1
        )
