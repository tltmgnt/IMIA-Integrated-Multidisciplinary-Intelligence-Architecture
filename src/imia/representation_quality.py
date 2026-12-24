"""WMC-01 representation-quality evaluation against explicit baselines.

The evaluator consumes caller-supplied held-out numeric state predictions. It
measures predictive utility and feature coverage; it does not validate latent
semantics, causality, physical grounding, or scientific truth.
"""
from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from typing import Any

from imia.world_model_challenge import (
    WorldModelChallengeError,
    _numeric_map,
    evaluate_state_prediction,
)


def _skill_score(model_error: float, baseline_error: float) -> float | None:
    """Return 1 - model/baseline; undefined when the baseline error is zero."""
    if baseline_error == 0.0:
        return None
    return 1.0 - model_error / baseline_error


def evaluate_representation_trial(
    trial: Mapping[str, Any], *, required_features: Sequence[str] | None = None
) -> dict[str, Any]:
    """Evaluate one model/seed on held-out data against persistence and shuffled baselines."""
    required = {
        "trial_id", "model_id", "model_version", "seed", "dataset_split",
        "predicted_state", "persistence_baseline_state",
        "shuffled_baseline_state", "observed_state",
    }
    if not isinstance(trial, Mapping) or not required.issubset(trial):
        raise WorldModelChallengeError("representation trial is missing required fields")
    for field in ("trial_id", "model_id", "model_version"):
        if not isinstance(trial[field], str) or not trial[field].strip():
            raise WorldModelChallengeError(f"{field} must be a non-empty string")
    seed = trial["seed"]
    if isinstance(seed, bool) or not isinstance(seed, int) or seed < 0:
        raise WorldModelChallengeError("seed must be a non-negative integer")
    if trial["dataset_split"] not in {"validation", "test", "ood"}:
        raise WorldModelChallengeError("representation evaluation requires held-out data")

    observed = _numeric_map("observed_state", trial["observed_state"])
    predicted = _numeric_map("predicted_state", trial["predicted_state"])
    persistence = _numeric_map("persistence_baseline_state", trial["persistence_baseline_state"])
    shuffled = _numeric_map("shuffled_baseline_state", trial["shuffled_baseline_state"])
    feature_set = set(observed)
    if any(set(values) != feature_set for values in (predicted, persistence, shuffled)):
        raise WorldModelChallengeError("model and baseline feature sets must match outcomes")

    required_set = set(required_features or feature_set)
    if not required_set or not all(isinstance(k, str) and k for k in required_set):
        raise WorldModelChallengeError("required_features must contain non-empty strings")
    missing = sorted(required_set - feature_set)
    if missing:
        raise WorldModelChallengeError(f"required features missing from trial: {missing}")

    options = {"tolerances": trial.get("tolerances"), "weights": trial.get("weights")}
    model_eval = evaluate_state_prediction(predicted, observed, **options)
    persistence_eval = evaluate_state_prediction(persistence, observed, **options)
    shuffled_eval = evaluate_state_prediction(shuffled, observed, **options)

    return {
        "schema": "imia.wmc01-representation-trial/1.0",
        "trial_id": trial["trial_id"], "model_id": trial["model_id"],
        "model_version": trial["model_version"], "seed": seed,
        "dataset_split": trial["dataset_split"],
        "feature_count": len(feature_set),
        "required_feature_count": len(required_set),
        "required_feature_coverage": len(required_set & feature_set) / len(required_set),
        "model_mae": model_eval["mean_absolute_error"],
        "model_weighted_mae": model_eval["weighted_mean_absolute_error"],
        "persistence_mae": persistence_eval["mean_absolute_error"],
        "shuffled_mae": shuffled_eval["mean_absolute_error"],
        "skill_vs_persistence": _skill_score(
            model_eval["mean_absolute_error"], persistence_eval["mean_absolute_error"]
        ),
        "skill_vs_shuffled": _skill_score(
            model_eval["mean_absolute_error"], shuffled_eval["mean_absolute_error"]
        ),
        "model_evaluation": model_eval,
        "persistence_evaluation": persistence_eval,
        "shuffled_evaluation": shuffled_eval,
        "interpretation": (
            "Held-out numeric state-prediction comparison only; not proof that a latent "
            "representation is semantically sufficient, causal, or physically grounded."
        ),
    }


def _mean_std(values: list[float]) -> dict[str, float]:
    mean = sum(values) / len(values)
    variance = sum((value - mean) ** 2 for value in values) / len(values)
    return {"mean": mean, "population_std": math.sqrt(variance)}


def aggregate_representation_trials(
    trials: Sequence[Mapping[str, Any]], *, required_features: Sequence[str] | None = None
) -> dict[str, Any]:
    """Aggregate held-out evaluations descriptively, preserving every trial."""
    if isinstance(trials, (str, bytes)) or not isinstance(trials, Sequence) or not trials:
        raise WorldModelChallengeError("trials must be a non-empty sequence")
    evaluated = [
        evaluate_representation_trial(t, required_features=required_features) for t in trials
    ]
    ids = [item["trial_id"] for item in evaluated]
    if len(set(ids)) != len(ids):
        raise WorldModelChallengeError("trial_id values must be unique")
    model_versions = {(item["model_id"], item["model_version"]) for item in evaluated}
    splits = {item["dataset_split"] for item in evaluated}
    if len(model_versions) != 1 or len(splits) != 1:
        raise WorldModelChallengeError("aggregate one model version and one dataset split at a time")

    metrics = {
        field: _mean_std([item[field] for item in evaluated])
        for field in ("model_mae", "persistence_mae", "shuffled_mae")
    }
    return {
        "schema": "imia.wmc01-representation-summary/1.0",
        "model_id": evaluated[0]["model_id"], "model_version": evaluated[0]["model_version"],
        "dataset_split": evaluated[0]["dataset_split"],
        "trial_count": len(evaluated),
        "distinct_seed_count": len({item["seed"] for item in evaluated}),
        "metrics": metrics, "trials": evaluated,
        "limitations": [
            "Population standard deviation is descriptive; no confidence interval or significance test is computed.",
            "Baseline skill is undefined (null) when baseline MAE is exactly zero.",
            "Feature coverage is schema coverage, not proof that features capture all task-relevant state.",
            "OOD generalization is evaluated only when dataset_split is ood.",
            "Results depend on caller-supplied split integrity, units, feature semantics, and baseline construction.",
            "No causal, physical-grounding, planning, or scientific-truth claim follows from these metrics.",
        ],
    }
