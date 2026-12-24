"""WMC-02 action-conditioning benchmark.

Compares held-out next-state predictions made with observed actions, zeroed
actions, and caller-supplied shuffled actions. This is predictive evaluation,
not causal effect identification.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from imia.world_model_challenge import WorldModelChallengeError, evaluate_state_prediction


def evaluate_action_conditioning_trial(
    trial: Mapping[str, Any], *, tolerances=None, weights=None
) -> dict[str, Any]:
    required = {
        "trial_id", "model_id", "model_version", "seed", "dataset_split",
        "action_conditioned_prediction", "zero_action_prediction",
        "shuffled_action_prediction", "observed_next_state",
        "action_shuffle_method", "action_permutation_seed",
    }
    if not isinstance(trial, Mapping) or not required.issubset(trial):
        raise WorldModelChallengeError("WMC-02 trial is missing required fields")
    for field in ("trial_id", "model_id", "model_version", "action_shuffle_method"):
        if not isinstance(trial[field], str) or not trial[field].strip():
            raise WorldModelChallengeError(f"{field} must be a non-empty string")
    for field in ("seed", "action_permutation_seed"):
        value = trial[field]
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise WorldModelChallengeError(f"{field} must be a non-negative integer")
    if trial["dataset_split"] not in {"validation", "test", "ood"}:
        raise WorldModelChallengeError("WMC-02 requires validation, test, or ood data")
    if trial["action_shuffle_method"].lower() in {"none", "identity", "unshuffled"}:
        raise WorldModelChallengeError("shuffled-action control must declare a non-identity method")

    predictions = {
        "action_conditioned": trial["action_conditioned_prediction"],
        "zero_action": trial["zero_action_prediction"],
        "shuffled_action": trial["shuffled_action_prediction"],
    }
    observed = trial["observed_next_state"]
    evaluations = {
        name: evaluate_state_prediction(
            prediction, observed, tolerances=tolerances, weights=weights
        )
        for name, prediction in predictions.items()
    }
    conditioned_mae = evaluations["action_conditioned"]["mean_absolute_error"]
    zero_mae = evaluations["zero_action"]["mean_absolute_error"]
    shuffled_mae = evaluations["shuffled_action"]["mean_absolute_error"]

    return {
        "schema": "imia.wmc02-action-conditioning-trial/1.0",
        "trial_id": trial["trial_id"],
        "model_id": trial["model_id"],
        "model_version": trial["model_version"],
        "seed": trial["seed"],
        "dataset_split": trial["dataset_split"],
        "action_shuffle_method": trial["action_shuffle_method"],
        "action_permutation_seed": trial["action_permutation_seed"],
        "action_conditioned_mae": conditioned_mae,
        "zero_action_mae": zero_mae,
        "shuffled_action_mae": shuffled_mae,
        "improvement_vs_zero_action": zero_mae - conditioned_mae,
        "improvement_vs_shuffled_action": shuffled_mae - conditioned_mae,
        "beats_zero_action": conditioned_mae < zero_mae,
        "beats_shuffled_action": conditioned_mae < shuffled_mae,
        "evaluations": evaluations,
        "interpretation": (
            "Predictive action-conditioning comparison only. It does not identify "
            "causal effects, validate intervention assumptions, or establish physical grounding."
        ),
    }


def aggregate_action_conditioning_trials(
    trials: Sequence[Mapping[str, Any]], *, tolerances=None, weights=None
) -> dict[str, Any]:
    """Aggregate WMC-02 trials for one model/version and one held-out split."""
    if isinstance(trials, (str, bytes)) or not isinstance(trials, Sequence) or not trials:
        raise WorldModelChallengeError("trials must be a non-empty sequence")
    results = [
        evaluate_action_conditioning_trial(t, tolerances=tolerances, weights=weights)
        for t in trials
    ]
    ids = [item["trial_id"] for item in results]
    if len(set(ids)) != len(ids):
        raise WorldModelChallengeError("trial_id values must be unique")
    if len({(x["model_id"], x["model_version"]) for x in results}) != 1:
        raise WorldModelChallengeError("aggregate one model version at a time")
    if len({x["dataset_split"] for x in results}) != 1:
        raise WorldModelChallengeError("aggregate one dataset split at a time")

    fields = (
        "action_conditioned_mae", "zero_action_mae", "shuffled_action_mae",
        "improvement_vs_zero_action", "improvement_vs_shuffled_action",
    )
    metrics = {}
    for field in fields:
        values = [float(x[field]) for x in results]
        mean = sum(values) / len(values)
        variance = sum((v - mean) ** 2 for v in values) / len(values)
        metrics[field] = {"mean": mean, "population_std": variance ** 0.5}
    return {
        "schema": "imia.wmc02-action-conditioning-summary/1.0",
        "model_id": results[0]["model_id"],
        "model_version": results[0]["model_version"],
        "dataset_split": results[0]["dataset_split"],
        "trial_count": len(results),
        "distinct_seed_count": len({x["seed"] for x in results}),
        "beats_zero_action_count": sum(x["beats_zero_action"] for x in results),
        "beats_shuffled_action_count": sum(x["beats_shuffled_action"] for x in results),
        "metrics": metrics,
        "trials": results,
        "limitations": [
            "The evaluator cannot verify that shuffled actions were actually permuted correctly.",
            "The zero-action and shuffled-action controls are predictive baselines, not randomized interventions.",
            "Descriptive population standard deviations are not confidence intervals or significance tests.",
            "Action-conditioning gains do not establish causal identification or physical understanding.",
            "A causal claim requires a separate intervention design, assumptions, diagnostics, and sensitivity analysis.",
        ],
    }
