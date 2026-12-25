"""Evidence-conditioned comparison of competing predictive models.

Scores and posterior weights are conditional on caller-supplied predictions,
priors and case-independence assumptions. They are not proof or causal findings.
"""
from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from typing import Any

SCHEMA = "imia.adaptive-reasoning-comparison.v1"


def compare_reasoning_models(models: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """Compare model predictions on the same observed cases using proper scores.

    Each model has: model_id, prior, and predictions. Each prediction has
    case_id, probabilities (outcome -> probability), and observed_outcome.
    Posterior weights use the product likelihood across cases, conditional on
    the declared conditional-independence approximation.
    """
    if not isinstance(models, Sequence) or not models:
        raise ValueError("models must be a non-empty sequence")
    normalized = []
    seen_ids = set()
    reference_cases = None
    for model in models:
        if not isinstance(model, Mapping):
            raise TypeError("each model must be a mapping")
        model_id = model.get("model_id")
        prior = model.get("prior")
        predictions = model.get("predictions")
        if not isinstance(model_id, str) or not model_id.strip() or model_id in seen_ids:
            raise ValueError("model_id values must be unique non-empty strings")
        seen_ids.add(model_id)
        if (isinstance(prior, bool) or not isinstance(prior, (int, float))
                or not math.isfinite(prior) or prior < 0 or prior > 1):
            raise ValueError(f"{model_id}: prior must be finite and in [0, 1]")
        if not isinstance(predictions, Sequence) or not predictions:
            raise ValueError(f"{model_id}: predictions must be non-empty")
        indexed = {}
        for prediction in predictions:
            if not isinstance(prediction, Mapping):
                raise ValueError(f"{model_id}: prediction must be a mapping")
            case_id = prediction.get("case_id")
            observed = prediction.get("observed_outcome")
            distribution = prediction.get("probabilities")
            if not isinstance(case_id, str) or not case_id.strip() or case_id in indexed:
                raise ValueError(f"{model_id}: case IDs must be unique non-empty strings")
            if not isinstance(observed, str) or not observed:
                raise ValueError(f"{model_id}/{case_id}: observed_outcome is required")
            if not isinstance(distribution, Mapping) or not distribution:
                raise ValueError(f"{model_id}/{case_id}: probabilities must be a non-empty mapping")
            if any(not isinstance(label, str) or not label.strip()
                   for label in distribution):
                raise ValueError(f"{model_id}/{case_id}: outcome labels must be non-empty strings")
            values = list(distribution.values())
            if any(isinstance(p, bool) or not isinstance(p, (int, float))
                   or not math.isfinite(p) or p < 0 or p > 1 for p in values):
                raise ValueError(f"{model_id}/{case_id}: probabilities must be finite and in [0, 1]")
            if not math.isclose(sum(values), 1.0, rel_tol=1e-9, abs_tol=1e-9):
                raise ValueError(f"{model_id}/{case_id}: probabilities must sum to 1")
            if observed not in distribution:
                raise ValueError(f"{model_id}/{case_id}: observed outcome is not in distribution")
            indexed[case_id] = {"observed": observed, "probabilities": dict(distribution)}
        cases = set(indexed)
        if reference_cases is None:
            reference_cases = cases
        elif cases != reference_cases:
            raise ValueError("all models must be evaluated on exactly the same case IDs")
        normalized.append({"model_id": model_id, "prior": float(prior), "predictions": indexed})

    prior_total = sum(item["prior"] for item in normalized)
    if prior_total <= 0:
        raise ValueError("at least one model prior must be positive")
    for item in normalized:
        item["prior"] /= prior_total

    case_ids = sorted(reference_cases or [])
    outcomes_by_case = {}
    for case_id in case_ids:
        observed_values = {item["predictions"][case_id]["observed"] for item in normalized}
        if len(observed_values) != 1:
            raise ValueError(f"models disagree on observed outcome for case {case_id}")
        observed = next(iter(observed_values))
        label_sets = [
            set(item["predictions"][case_id]["probabilities"]) for item in normalized
        ]
        if any(labels != label_sets[0] for labels in label_sets[1:]):
            raise ValueError(f"models use different outcome labels for case {case_id}")
        labels = sorted(label_sets[0])
        outcomes_by_case[case_id] = (observed, labels)

    scored = []
    log_weights = []
    for item in normalized:
        log_loss_sum = 0.0
        brier_sum = 0.0
        log_likelihood = 0.0
        impossible = False
        for case_id in case_ids:
            observed, labels = outcomes_by_case[case_id]
            distribution = item["predictions"][case_id]["probabilities"]
            p_observed = float(distribution[observed])
            if p_observed <= 0:
                impossible = True
                log_likelihood = -math.inf
                log_loss_sum = math.inf
            elif not impossible:
                log_loss_sum -= math.log(p_observed)
                log_likelihood += math.log(p_observed)
            brier_sum += sum(
                (float(distribution.get(label, 0.0)) - (1.0 if label == observed else 0.0)) ** 2
                for label in labels
            )
        count = len(case_ids)
        scored.append({
            "model_id": item["model_id"],
            "prior": item["prior"],
            "mean_log_loss": log_loss_sum / count,
            "mean_multiclass_brier_score": brier_sum / count,
            "log_likelihood": log_likelihood,
            "impossible_observed_sequence": impossible,
        })
        log_weights.append(
            math.log(item["prior"]) + log_likelihood
            if item["prior"] > 0 and not impossible else -math.inf
        )

    finite_weights = [value for value in log_weights if math.isfinite(value)]
    if not finite_weights:
        raise ValueError("all candidate models assign zero probability to observed evidence")
    maximum = max(finite_weights)
    weights = [math.exp(value - maximum) if math.isfinite(value) else 0.0 for value in log_weights]
    total = sum(weights)
    for item, weight in zip(scored, weights):
        item["posterior_weight"] = weight / total
    scored.sort(key=lambda item: (item["mean_log_loss"], item["mean_multiclass_brier_score"], item["model_id"]))
    return {
        "schema": SCHEMA,
        "case_count": len(case_ids),
        "case_ids": case_ids,
        "models": scored,
        "ranking": [item["model_id"] for item in scored],
        "posterior_weights_conditional_on_model": {
            item["model_id"]: item["posterior_weight"] for item in scored
        },
        "assumptions": [
            "Predictions are calibrated probabilities only if independently calibrated as such.",
            "Posterior weights assume conditional independence of the supplied cases given each model.",
            "All scores are conditional on the supplied outcome labels and evaluation cases.",
        ],
        "model_selection_is_not_truth": True,
        "causality_established": False,
        "scientific_claim_promoted": False,
    }
