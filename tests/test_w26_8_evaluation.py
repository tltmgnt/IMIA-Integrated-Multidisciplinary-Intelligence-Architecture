import pytest

from imia.active_learning import ExperimentCandidate
from imia.w26_8_evaluation import evaluate_held_out_active_learning


def _candidates():
    return [
        ExperimentCandidate("informative", {
            "A": {"yes": 0.9, "no": 0.1},
            "B": {"yes": 0.1, "no": 0.9},
        }),
        ExperimentCandidate("weak", {
            "A": {"yes": 0.65, "no": 0.35},
            "B": {"yes": 0.35, "no": 0.65},
        }),
    ]


def _case(case_id="held-1", observed=None, stratum="domain-a"):
    return {
        "case_id": case_id,
        "stratum": stratum,
        "priors": {"A": 0.5, "B": 0.5},
        "candidates": _candidates(),
        "observed_outcomes": observed or {"informative": "yes", "weak": "yes"},
    }


def test_held_out_evaluation_compares_expected_and_realized_gain():
    result = evaluate_held_out_active_learning(
        training_case_ids=["train-1"],
        held_out_cases=[_case(), _case("held-2", {"informative": "no", "weak": "yes"}, "domain-b")],
        baselines={"weak_baseline": "weak"},
    )
    assert result["held_out_case_count"] == 2
    assert result["method_summary"]["active_learning"]["mean_expected_information_gain_bits"] > 0
    assert "mean_realized_information_gain_bits" in result["method_summary"]["active_learning"]
    assert result["paired_baseline_comparisons"]["weak_baseline"]["case_count"] == 2
    assert set(result["stratified_summary"]) == {"domain-a", "domain-b"}
    assert result["experiment_executed_by_evaluator"] is False


def test_pointwise_realized_information_gain_is_not_clamped():
    # Under a skewed prior, an outcome favoring the low-prior hypothesis increases entropy.
    case = {
        "case_id": "negative-gain",
        "priors": {"A": 0.99, "B": 0.01},
        "candidates": [ExperimentCandidate("e", {
            "A": {"rare": 0.01, "common": 0.99},
            "B": {"rare": 0.99, "common": 0.01},
        })],
        "observed_outcomes": {"e": "rare"},
    }
    result = evaluate_held_out_active_learning(
        training_case_ids=[], held_out_cases=[case], baselines={"same": "e"},
    )
    realized = result["cases"][0]["methods"]["active_learning"]["realized_information_gain_bits"]
    assert realized < 0


def test_rejects_train_test_overlap_and_duplicate_held_out_ids():
    with pytest.raises(ValueError, match="overlaps"):
        evaluate_held_out_active_learning(
            training_case_ids=["same"], held_out_cases=[_case("same")],
            baselines={"weak": "weak"},
        )
    with pytest.raises(ValueError, match="unique"):
        evaluate_held_out_active_learning(
            training_case_ids=[], held_out_cases=[_case("dup"), _case("dup")],
            baselines={"weak": "weak"},
        )


def test_rejects_unknown_baseline_and_infeasible_baseline():
    with pytest.raises(ValueError, match="unknown experiment"):
        evaluate_held_out_active_learning(
            training_case_ids=[], held_out_cases=[_case()],
            baselines={"missing": "not-there"},
        )


def test_rejects_zero_predictive_probability_observation():
    case = {
        "case_id": "impossible-observation",
        "priors": {"A": 1.0, "B": 0.0},
        "candidates": [ExperimentCandidate("e", {
            "A": {"yes": 1.0, "no": 0.0},
            "B": {"yes": 0.0, "no": 1.0},
        })],
        "observed_outcomes": {"e": "no"},
    }
    with pytest.raises(ValueError, match="zero predictive probability"):
        evaluate_held_out_active_learning(
            training_case_ids=[], held_out_cases=[case], baselines={"same": "e"},
        )


def test_requires_observed_outcome_for_every_candidate():
    case = _case()
    case["observed_outcomes"] = {"informative": "yes"}
    with pytest.raises(ValueError, match="cover exactly"):
        evaluate_held_out_active_learning(
            training_case_ids=[], held_out_cases=[case], baselines={"weak": "weak"},
        )
