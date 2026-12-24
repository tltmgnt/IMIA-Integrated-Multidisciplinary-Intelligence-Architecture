"""Evaluate experiment forecasts against retained computational outcomes.

Forecast probabilities are optional and must be explicitly supplied by a caller.
W3.13 heuristic ranking scores are not probabilities and are never converted.
Evaluation records support later calibration analysis; this module does not
automatically update a model, promote knowledge, or establish scientific truth.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Any, Iterable

SCHEMA = "imia.experiment-evaluation.v1"
OUTCOMES = (
    "REPRODUCED_FEASIBLE_CANDIDATE",
    "REPRODUCED_NO_FEASIBLE_CANDIDATE",
    "EXECUTION_FAILED",
    "REPLAY_INVALID",
    "REPLAY_DIVERGED",
)


@dataclass(frozen=True)
class ExperimentOutcomeForecast:
    candidate_id: str
    probabilities: tuple[tuple[str, float], ...]

    def validate(self) -> list[str]:
        errors: list[str] = []
        if not isinstance(self.candidate_id, str) or not self.candidate_id.strip():
            errors.append("candidate_id must be non-empty")
        if not isinstance(self.probabilities, tuple) or not self.probabilities:
            errors.append("probabilities must be a non-empty tuple")
            return errors
        labels: set[str] = set()
        total = 0.0
        for item in self.probabilities:
            if not isinstance(item, tuple) or len(item) != 2:
                errors.append("each probability entry must be an (outcome, probability) tuple")
                continue
            label, probability = item
            if label not in OUTCOMES:
                errors.append(f"unsupported forecast outcome: {label}")
            if label in labels:
                errors.append(f"duplicate forecast outcome: {label}")
            labels.add(label)
            if (isinstance(probability, bool) or not isinstance(probability, (int, float))
                    or not math.isfinite(probability) or not 0 <= probability <= 1):
                errors.append(f"probability for {label} must be finite and between 0 and 1")
            else:
                total += probability
        if labels != set(OUTCOMES):
            errors.append("forecast must include every supported outcome exactly once")
        if not math.isclose(total, 1.0, rel_tol=0.0, abs_tol=1e-9):
            errors.append("forecast probabilities must sum to 1")
        return errors


def _distribution_entropy(distribution: dict[str, float], field: str) -> float:
    if not isinstance(distribution, dict) or set(distribution) != set(OUTCOMES):
        raise ValueError(f"{field} must cover the complete supported outcome space")
    values: list[float] = []
    for label in OUTCOMES:
        value = distribution[label]
        if (isinstance(value, bool) or not isinstance(value, (int, float))
                or not math.isfinite(value) or not 0 <= value <= 1):
            raise ValueError(f"{field}[{label}] must be finite and between 0 and 1")
        values.append(float(value))
    if not math.isclose(sum(values), 1.0, rel_tol=0.0, abs_tol=1e-9):
        raise ValueError(f"{field} probabilities must sum to 1")
    return -sum(p * math.log2(p) for p in values if p > 0)


def evaluate_experiment_result(
    result: dict[str, Any],
    *,
    forecast: ExperimentOutcomeForecast | None = None,
    prior_uncertainty: dict[str, float] | None = None,
    posterior_uncertainty: dict[str, float] | None = None,
) -> dict[str, Any]:
    """Compare an explicitly forecast outcome with the actual W3.12 result."""
    if not isinstance(result, dict):
        raise ValueError("result must be an object")
    outcome = result.get("outcome")
    if outcome not in OUTCOMES:
        raise ValueError("result contains an unsupported experiment outcome")
    task_id = result.get("task_id")
    if not isinstance(task_id, str) or not task_id.strip():
        raise ValueError("result task_id must be non-empty")

    if (prior_uncertainty is None) != (posterior_uncertainty is None):
        raise ValueError("prior and posterior uncertainty distributions must be supplied together")
    prior_entropy = posterior_entropy = entropy_reduction = None
    if prior_uncertainty is not None:
        prior_entropy = _distribution_entropy(prior_uncertainty, "prior_uncertainty")
        posterior_entropy = _distribution_entropy(posterior_uncertainty, "posterior_uncertainty")
        entropy_reduction = prior_entropy - posterior_entropy

    forecast_data = None
    brier_score = surprisal_bits = None
    zero_probability_observed = False
    evaluation_status = "NOT_EVALUABLE"
    if forecast is not None:
        errors = forecast.validate()
        if errors:
            raise ValueError("; ".join(errors))
        probabilities = dict(forecast.probabilities)
        brier_score = sum(
            (probabilities[label] - (1.0 if label == outcome else 0.0)) ** 2
            for label in OUTCOMES
        )
        observed_probability = probabilities[outcome]
        zero_probability_observed = observed_probability == 0
        surprisal_bits = -math.log2(observed_probability) if observed_probability > 0 else None
        evaluation_status = "SCORED"
        forecast_data = {
            "candidate_id": forecast.candidate_id,
            "probabilities": {label: probabilities[label] for label in OUTCOMES},
            "forecast_source": "explicit_caller_declaration",
        }

    return {
        "schema": SCHEMA,
        "task_id": task_id,
        "actual_outcome": outcome,
        "forecast": forecast_data,
        "evaluation_status": evaluation_status,
        "brier_score": brier_score,
        "surprisal_bits": surprisal_bits,
        "zero_probability_observed": zero_probability_observed,
        "prior_entropy_bits": prior_entropy,
        "posterior_entropy_bits": posterior_entropy,
        "entropy_reduction_bits": entropy_reduction,
        "uncertainty_reduction_measured": entropy_reduction is not None,
        "knowledge_promoted": False,
        "model_updated": False,
        "scientific_truth_established": False,
    }


def summarize_experiment_evaluations(
    records: Iterable[dict[str, Any]],
) -> dict[str, Any]:
    """Aggregate only scored forecasts; retain explicit non-evaluable counts."""
    items = tuple(records)
    if any(not isinstance(item, dict) or item.get("schema") != SCHEMA for item in items):
        raise ValueError("all records must use the experiment-evaluation schema")
    scored = [item for item in items if item.get("evaluation_status") == "SCORED"]
    briers = [item["brier_score"] for item in scored]
    entropy_values = [
        item["entropy_reduction_bits"] for item in items
        if item.get("uncertainty_reduction_measured") is True
    ]
    return {
        "schema": "imia.experiment-evaluation-summary.v1",
        "records_total": len(items),
        "records_scored": len(scored),
        "records_not_evaluable": len(items) - len(scored),
        "mean_brier_score": sum(briers) / len(briers) if briers else None,
        "mean_surprisal_bits": (
            sum(item["surprisal_bits"] for item in scored
                if item["surprisal_bits"] is not None)
            / sum(1 for item in scored if item["surprisal_bits"] is not None)
            if any(item["surprisal_bits"] is not None for item in scored) else None
        ),
        "zero_probability_observed_count": sum(
            1 for item in scored if item["zero_probability_observed"]
        ),
        "uncertainty_reduction_measured_count": len(entropy_values),
        "mean_entropy_reduction_bits": (
            sum(entropy_values) / len(entropy_values) if entropy_values else None
        ),
        "automatic_learning_performed": False,
        "scientific_truth_established": False,
    }
