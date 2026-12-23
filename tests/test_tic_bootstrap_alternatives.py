import pytest

from imia.tic_bootstrap_alternatives import (
    evaluate_heldout_alternatives,
    heldout_population_scenarios,
)


def test_heldout_scenarios_are_exactly_sixteen_points_and_reproducible():
    first = heldout_population_scenarios()
    assert first == heldout_population_scenarios()
    assert [x["scenario_id"] for x in first] == [
        "ellipse_16_2_to_0_8", "square_grid_4x4",
        "two_separated_clusters_16", "crescent_arc_16",
    ]
    assert all(len(x["points"]) == 16 for x in first)


def test_alternative_comparison_is_reproducible_and_reports_all_methods():
    scenario = heldout_population_scenarios()[0]
    kwargs = dict(sample_sizes=(4,), trials=2, replicates=3, seed=23,
                  max_dimension=1, max_points=16, max_simplices=2000)
    first = evaluate_heldout_alternatives([scenario], **kwargs)
    assert first == evaluate_heldout_alternatives([scenario], **kwargs)
    cell = first["scenarios"][0]["sample_size_results"][0]
    methods = {x["method"]: x for x in cell["method_results"]}
    assert set(methods) == {
        "iid_bootstrap", "m_out_of_n_subsampling",
        "delete_one_jackknife", "delete_one_jackknife_max",
    }
    assert methods["m_out_of_n_subsampling"]["outcomes"][0]["m"] == 3
    assert all(x["trial_count"] == 2 for x in methods.values())
    assert all("radius_summary" in x for x in methods.values())
    assert first["report_schema_version"] == "1.0.0"
    assert first["scientific_truth_established"] is False


@pytest.mark.parametrize("kwargs", [
    {"trials": 0}, {"replicates": 1}, {"seed": -1}, {"sample_sizes": (1,)},
])
def test_heldout_comparison_rejects_invalid_settings(kwargs):
    settings = dict(sample_sizes=(4,), trials=1, replicates=2, seed=1,
                    max_dimension=1, max_points=16)
    settings.update(kwargs)
    with pytest.raises(ValueError):
        evaluate_heldout_alternatives([heldout_population_scenarios()[0]], **settings)


@pytest.mark.parametrize("bad_points", [
    None,
    [(0.0, 0.0)] * 15,
    [(0.0, 0.0)] * 15 + [(float("nan"), 1.0)],
    [(0.0, 0.0)] * 15 + [(0.0,)],
])
def test_heldout_comparison_rejects_malformed_population_coordinates(bad_points):
    scenario = {"scenario_id": "bad", "points": bad_points}
    with pytest.raises(ValueError):
        evaluate_heldout_alternatives(
            [scenario], sample_sizes=(4,), trials=1, replicates=2,
            seed=1, max_dimension=1, max_points=16,
        )


def test_heldout_comparison_rejects_invalid_filtration_limits():
    scenario = heldout_population_scenarios()[0]
    with pytest.raises(ValueError, match="max_dimension"):
        evaluate_heldout_alternatives(
            [scenario], sample_sizes=(4,), trials=1, replicates=2,
            max_dimension=0,
        )
