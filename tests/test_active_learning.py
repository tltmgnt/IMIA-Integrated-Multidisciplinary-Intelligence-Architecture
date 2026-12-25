import math

import pytest

from imia.active_learning import ExperimentCandidate, rank_experiments


def test_expected_information_gain_ranks_discriminating_experiment_first():
    priors = {"H_A": 0.5, "H_B": 0.5}
    informative = ExperimentCandidate("discriminating", {
        "H_A": {"positive": 0.9, "negative": 0.1},
        "H_B": {"positive": 0.1, "negative": 0.9},
    })
    uninformative = ExperimentCandidate("uninformative", {
        "H_A": {"positive": 0.5, "negative": 0.5},
        "H_B": {"positive": 0.5, "negative": 0.5},
    })
    result = rank_experiments(priors, [uninformative, informative])
    assert result["selected_experiment_id"] == "discriminating"
    assert result["recommendations"][0]["expected_information_gain_bits"] > 0.5
    assert math.isclose(result["recommendations"][1]["expected_information_gain_bits"], 0.0)
    assert result["experiment_executed"] is False


def test_cost_risk_and_feasibility_are_applied_before_recommendation():
    candidates = [
        ExperimentCandidate("cheap", {"A": {"yes": 0.8, "no": 0.2},
                                      "B": {"yes": 0.2, "no": 0.8}}, cost=1, risk=0.1),
        ExperimentCandidate("too-costly", {"A": {"yes": 0.8, "no": 0.2},
                                           "B": {"yes": 0.2, "no": 0.8}}, cost=10),
        ExperimentCandidate("unsafe", {"A": {"yes": 0.8, "no": 0.2},
                                       "B": {"yes": 0.2, "no": 0.8}}, risk=0.9),
        ExperimentCandidate("infeasible", {"A": {"yes": 0.8, "no": 0.2},
                                           "B": {"yes": 0.2, "no": 0.8}}, feasible=False),
    ]
    result = rank_experiments({"A": 0.5, "B": 0.5}, candidates,
                              max_cost=2, max_risk=0.5)
    assert [item["experiment_id"] for item in result["recommendations"]] == ["cheap"]
    assert len(result["rejected"]) == 3


def test_invalid_probability_models_fail_closed():
    with pytest.raises(ValueError, match="sum to 1"):
        rank_experiments({"A": 0.5, "B": 0.5}, [
            ExperimentCandidate("bad", {"A": {"yes": 0.7, "no": 0.2},
                                         "B": {"yes": 0.2, "no": 0.8}})
        ])
    with pytest.raises(ValueError, match="exactly one"):
        rank_experiments({"A": 1.0}, [
            ExperimentCandidate("bad", {"B": {"yes": 1.0}})
        ])
