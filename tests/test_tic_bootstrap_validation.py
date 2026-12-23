import pytest

from imia.tic_bootstrap_validation import (
    evaluate_iid_bootstrap_coverage,
    synthetic_population_scenarios,
)


def _small_scenario():
    return {
        "scenario_id": "line_population",
        "points": [(0.0, 0.0), (1.0, 0.0), (2.0, 0.0),
                   (3.0, 0.0), (4.0, 0.0), (5.0, 0.0)],
    }


def test_known_truth_coverage_evaluator_is_reproducible_and_fail_closed():
    kwargs = {
        "sample_sizes": (4,),
        "trials": 3,
        "replicates": 5,
        "seed": 17,
        "max_dimension": 1,
        "max_points": 8,
    }
    first = evaluate_iid_bootstrap_coverage([_small_scenario()], **kwargs)
    second = evaluate_iid_bootstrap_coverage([_small_scenario()], **kwargs)
    assert first == second
    assert first["analysis"] == "imia_rips_bootstrap_known_truth_coverage_v1"
    result = first["scenarios"][0]["sample_size_results"][0]
    assert result["trial_count"] == 3
    assert 0 <= result["empirical_coverage"] <= 1
    assert result["coverage_monte_carlo_wilson_95"] is not None
    assert all("covered" in outcome for outcome in result["outcomes"])
    assert first["scientific_truth_established"] is False
    assert first["real_world_calibration_established"] is False
    assert "confidence_interval" not in result


def test_known_truth_coverage_evaluator_exposes_synthetic_scenarios():
    scenarios = synthetic_population_scenarios()
    assert [item["scenario_id"] for item in scenarios] == [
        "regular_circle_12",
        "two_compact_clusters_12",
        "rectangular_grid_12",
    ]
    assert all(len(item["points"]) == 12 for item in scenarios)


@pytest.mark.parametrize("kwargs", [
    {"trials": 0},
    {"replicates": 1},
    {"seed": -1},
    {"nominal_coverage": 1.0},
    {"sample_sizes": (1,)},
])
def test_known_truth_coverage_rejects_invalid_settings(kwargs):
    settings = {
        "sample_sizes": (4,),
        "trials": 2,
        "replicates": 3,
        "seed": 1,
        "max_dimension": 1,
        "max_points": 8,
    }
    settings.update(kwargs)
    with pytest.raises(ValueError):
        evaluate_iid_bootstrap_coverage([_small_scenario()], **settings)


def test_known_truth_coverage_rejects_duplicate_scenario_ids():
    with pytest.raises(ValueError, match="unique"):
        evaluate_iid_bootstrap_coverage(
            [_small_scenario(), _small_scenario()],
            sample_sizes=(4,), trials=1, replicates=2,
            seed=1, max_dimension=1, max_points=8,
        )
