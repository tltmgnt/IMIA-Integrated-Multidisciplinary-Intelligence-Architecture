import pytest

from imia.adaptive_reasoning import compare_reasoning_models


def model(model_id, p_yes):
    return {
        "model_id": model_id,
        "prior": 0.5,
        "predictions": [
            {"case_id": "case-1", "probabilities": {"yes": p_yes, "no": 1 - p_yes},
             "observed_outcome": "yes"},
            {"case_id": "case-2", "probabilities": {"yes": 0.7, "no": 0.3},
             "observed_outcome": "yes"},
        ],
    }


def test_competing_models_are_ranked_by_proper_predictive_scores():
    result = compare_reasoning_models([model("strong", 0.9), model("weak", 0.6)])
    assert result["ranking"][0] == "strong"
    assert result["models"][0]["mean_log_loss"] < result["models"][1]["mean_log_loss"]
    assert sum(result["posterior_weights_conditional_on_model"].values()) == pytest.approx(1.0)
    assert result["scientific_claim_promoted"] is False


def test_models_must_share_exact_cases_and_observed_outcomes():
    first = model("one", 0.8)
    second = model("two", 0.7)
    second["predictions"].pop()
    with pytest.raises(ValueError, match="same case IDs"):
        compare_reasoning_models([first, second])


def test_all_models_assigning_zero_probability_is_rejected():
    zero = {
        "model_id": "zero", "prior": 1.0,
        "predictions": [{"case_id": "c", "probabilities": {"yes": 0.0, "no": 1.0},
                         "observed_outcome": "yes"}],
    }
    with pytest.raises(ValueError, match="zero probability"):
        compare_reasoning_models([zero])

def test_models_must_use_same_outcome_space_per_case():
    first = model("one", 0.8)
    second = model("two", 0.7)
    second["predictions"][0]["probabilities"] = {"yes": 0.7, "other": 0.3}
    with pytest.raises(ValueError, match="different outcome labels"):
        compare_reasoning_models([first, second])

