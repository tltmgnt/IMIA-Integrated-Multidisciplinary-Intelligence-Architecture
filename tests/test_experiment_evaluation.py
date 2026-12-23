import math
import pytest

from imia.experiment_evaluation import (
    ExperimentOutcomeForecast,
    OUTCOMES,
    evaluate_experiment_result,
    summarize_experiment_evaluations,
)


def result(outcome="REPRODUCED_FEASIBLE_CANDIDATE"):
    return {"task_id": "task-1", "outcome": outcome}


def forecast(observed_probability=0.8):
    remainder = (1.0 - observed_probability) / (len(OUTCOMES) - 1)
    values = tuple(
        (label, observed_probability if label == OUTCOMES[0] else remainder)
        for label in OUTCOMES
    )
    return ExperimentOutcomeForecast("candidate-1", values)


def test_scores_explicit_forecast_against_actual_outcome():
    record = evaluate_experiment_result(result(), forecast=forecast())
    assert record["evaluation_status"] == "SCORED"
    assert record["brier_score"] == pytest.approx(
        (0.8 - 1) ** 2 + 4 * (0.05 ** 2)
    )
    assert record["surprisal_bits"] == pytest.approx(-math.log2(0.8))
    assert record["model_updated"] is False


def test_w313_heuristic_is_not_accepted_as_probability_forecast():
    heuristic = {"score": 0.82}
    with pytest.raises((AttributeError, ValueError)):
        evaluate_experiment_result(result(), forecast=heuristic)


def test_missing_forecast_is_preserved_as_not_evaluable():
    record = evaluate_experiment_result(result())
    assert record["evaluation_status"] == "NOT_EVALUABLE"
    assert record["brier_score"] is None


def test_zero_probability_observation_is_explicitly_flagged():
    record = evaluate_experiment_result(
        result(), forecast=forecast(observed_probability=0.0)
    )
    assert record["zero_probability_observed"] is True
    assert record["surprisal_bits"] is None
    assert record["brier_score"] == pytest.approx(1.25)


def test_entropy_reduction_requires_comparable_complete_distributions():
    prior = {label: 0.2 for label in OUTCOMES}
    posterior = {label: 0.0 for label in OUTCOMES}
    posterior[OUTCOMES[0]] = 1.0
    record = evaluate_experiment_result(
        result(), prior_uncertainty=prior, posterior_uncertainty=posterior
    )
    assert record["prior_entropy_bits"] == pytest.approx(math.log2(5))
    assert record["posterior_entropy_bits"] == 0
    assert record["entropy_reduction_bits"] == pytest.approx(math.log2(5))


def test_invalid_or_incomparable_uncertainty_is_rejected():
    prior = {label: 0.2 for label in OUTCOMES}
    with pytest.raises(ValueError, match="supplied together"):
        evaluate_experiment_result(result(), prior_uncertainty=prior)
    with pytest.raises(ValueError, match="complete supported outcome space"):
        evaluate_experiment_result(
            result(), prior_uncertainty={"A": 1.0}, posterior_uncertainty={"A": 1.0}
        )


def test_summary_reports_scored_and_not_evaluable_records():
    scored = evaluate_experiment_result(result(), forecast=forecast())
    missing = evaluate_experiment_result(
        result("EXECUTION_FAILED"), forecast=None
    )
    summary = summarize_experiment_evaluations((scored, missing))
    assert summary["records_total"] == 2
    assert summary["records_scored"] == 1
    assert summary["records_not_evaluable"] == 1
    assert summary["mean_brier_score"] == pytest.approx(scored["brier_score"])
    assert summary["automatic_learning_performed"] is False


def test_unknown_outcome_and_invalid_probability_fail_closed():
    with pytest.raises(ValueError, match="unsupported experiment outcome"):
        evaluate_experiment_result(result("UNKNOWN"))
    invalid = ExperimentOutcomeForecast(
        "candidate-1", tuple((label, 0.5) for label in OUTCOMES)
    )
    with pytest.raises(ValueError, match="sum to 1"):
        evaluate_experiment_result(result(), forecast=invalid)
