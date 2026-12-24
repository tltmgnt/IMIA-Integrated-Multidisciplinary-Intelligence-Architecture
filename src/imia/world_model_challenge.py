"""Auditable, domain-neutral evaluation primitives for action-conditioned prediction.

This module evaluates declared numeric state features. It does not train a model,
infer causality, establish physical grounding, or certify scientific truth.
"""
from __future__ import annotations
import math
from collections.abc import Mapping, Sequence
from typing import Any

CAMPAIGNS = {
    "WMC-01": "State representation and next-state prediction",
    "WMC-02": "Action-conditioned consequence prediction",
    "WMC-03": "Causal intervention design and identification",
    "WMC-04": "Long-horizon and hierarchical planning",
    "WMC-05": "Continual learning, adaptation, and forgetting",
    "WMC-06": "Autonomous scientific discovery with independent reproduction",
}

class WorldModelChallengeError(ValueError):
    """Raised when a trial is malformed or its evaluation is not well-defined."""

def _numeric_map(name: str, values: Mapping[str, Any]) -> dict[str, float]:
    if not isinstance(values, Mapping) or not values:
        raise WorldModelChallengeError(f"{name} must be a non-empty mapping")
    result: dict[str, float] = {}
    for key, value in values.items():
        if not isinstance(key, str) or not key.strip():
            raise WorldModelChallengeError(f"{name} keys must be non-empty strings")
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise WorldModelChallengeError(f"{name}.{key} must be numeric")
        number = float(value)
        if not math.isfinite(number):
            raise WorldModelChallengeError(f"{name}.{key} must be finite")
        result[key] = number
    return result

def evaluate_state_prediction(predicted_state, observed_state, *, tolerances=None, weights=None):
    """Compare numeric features using explicit tolerances; this is not causal validation."""
    predicted = _numeric_map("predicted_state", predicted_state)
    observed = _numeric_map("observed_state", observed_state)
    if set(predicted) != set(observed):
        raise WorldModelChallengeError("predicted and observed feature sets must match")
    tolerance_map = _numeric_map("tolerances", tolerances if tolerances is not None else {k: 0.0 for k in predicted})
    weight_map = _numeric_map("weights", weights if weights is not None else {k: 1.0 for k in predicted})
    if set(tolerance_map) != set(predicted) or set(weight_map) != set(predicted):
        raise WorldModelChallengeError("tolerances and weights must cover exactly the feature set")
    if any(v < 0 for v in tolerance_map.values()):
        raise WorldModelChallengeError("tolerances must be non-negative")
    if any(v <= 0 for v in weight_map.values()):
        raise WorldModelChallengeError("weights must be positive")
    errors = {k: abs(predicted[k] - observed[k]) for k in predicted}
    total_weight = sum(weight_map.values())
    within = {k: errors[k] <= tolerance_map[k] for k in errors}
    return {
        "schema": "imia.world-model-evaluation/1.0",
        "status": "PASS_TOLERANCE" if all(within.values()) else "FAIL_TOLERANCE",
        "feature_count": len(errors),
        "absolute_errors": errors,
        "mean_absolute_error": sum(errors.values()) / len(errors),
        "weighted_mean_absolute_error": sum(errors[k] * weight_map[k] for k in errors) / total_weight,
        "within_tolerance": within,
        "tolerances": tolerance_map,
        "weights": weight_map,
        "interpretation": "Numeric comparison only; not evidence of causality, physical grounding, general intelligence, or scientific truth.",
    }

def evaluate_prediction_trial(trial: Mapping[str, Any]) -> dict[str, Any]:
    required = {"trial_id", "campaign_id", "model_id", "model_version", "dataset_split",
                "observation_before", "action", "predicted_state", "observed_state"}
    if not isinstance(trial, Mapping) or not required.issubset(trial):
        raise WorldModelChallengeError("trial is missing required fields")
    for field in ("trial_id", "model_id", "model_version"):
        if not isinstance(trial[field], str) or not trial[field].strip():
            raise WorldModelChallengeError(f"{field} must be a non-empty string")
    if trial["campaign_id"] not in CAMPAIGNS:
        raise WorldModelChallengeError("unknown campaign_id")
    if trial["dataset_split"] not in {"validation", "test", "ood"}:
        raise WorldModelChallengeError("evaluation trials must use validation, test, or ood data")
    if not isinstance(trial["observation_before"], Mapping) or not trial["observation_before"]:
        raise WorldModelChallengeError("observation_before must be a non-empty mapping")
    if not isinstance(trial["action"], Mapping):
        raise WorldModelChallengeError("action must be a mapping")
    result = evaluate_state_prediction(trial["predicted_state"], trial["observed_state"],
                                       tolerances=trial.get("tolerances"), weights=trial.get("weights"))
    return {"trial_id": trial["trial_id"], "campaign_id": trial["campaign_id"],
            "model_id": trial["model_id"], "model_version": trial["model_version"],
            "dataset_split": trial["dataset_split"], "evaluation": result}

def aggregate_trials(trials: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """Produce descriptive aggregates only; no inferential statistics."""
    if isinstance(trials, (str, bytes)) or not isinstance(trials, Sequence) or not trials:
        raise WorldModelChallengeError("trials must be a non-empty sequence")
    evaluated = [evaluate_prediction_trial(t) for t in trials]
    ids = [item["trial_id"] for item in evaluated]
    if len(set(ids)) != len(ids):
        raise WorldModelChallengeError("trial_id values must be unique")
    errors = [v for item in evaluated for v in item["evaluation"]["absolute_errors"].values()]
    passed = sum(item["evaluation"]["status"] == "PASS_TOLERANCE" for item in evaluated)
    return {
        "schema": "imia.world-model-campaign-summary/1.0",
        "trial_count": len(evaluated),
        "passed_tolerance_count": passed,
        "failed_tolerance_count": len(evaluated) - passed,
        "pass_fraction": passed / len(evaluated),
        "mean_absolute_error_across_features": sum(errors) / len(errors),
        "trials": evaluated,
        "limitations": [
            "Descriptive aggregation only; no confidence interval or significance test.",
            "Causal effects require an appropriate intervention design and assumptions.",
            "Generalization requires held-out and out-of-distribution evaluation.",
            "A passing tolerance threshold is not scientific or operational authorization.",
        ],
    }


def evaluate_action_conditioning(action_conditioned_prediction, action_ablated_prediction,
                                observed_state, *, tolerances=None):
    """Compare action-conditioned predictions with an action-ablated baseline.

    Positive improvement means the action-conditioned prediction has lower MAE.
    This is a predictive ablation, not causal identification.
    """
    conditioned = evaluate_state_prediction(
        action_conditioned_prediction, observed_state, tolerances=tolerances
    )
    ablated = evaluate_state_prediction(
        action_ablated_prediction, observed_state, tolerances=tolerances
    )
    improvement = (
        ablated["mean_absolute_error"] - conditioned["mean_absolute_error"]
    )
    return {
        "schema": "imia.action-conditioning-ablation/1.0",
        "action_conditioned_mae": conditioned["mean_absolute_error"],
        "action_ablated_mae": ablated["mean_absolute_error"],
        "mae_improvement": improvement,
        "action_conditioning_improves_prediction": improvement > 0,
        "action_conditioned_evaluation": conditioned,
        "action_ablated_evaluation": ablated,
        "interpretation": (
            "Predictive ablation only. Improvement does not establish causal "
            "identification, intervention validity, or physical understanding."
        ),
    }
