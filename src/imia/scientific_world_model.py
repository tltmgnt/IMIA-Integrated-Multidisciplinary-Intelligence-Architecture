"""Explicit scientific state-transition models and uncertainty-aware simulation.

This module is a separate, interpretable engine; it is not JEPA and does not
infer physical laws or causal effects. Models are caller-declared affine
transition functions with explicit state/action variables and noise scales.
"""
from __future__ import annotations

import math
import random
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any


class ScientificWorldModelError(ValueError):
    """Raised when a model, transition, or simulation request is invalid."""


def _finite_map(name: str, values: Mapping[str, Any], *, allow_empty: bool = False) -> dict[str, float]:
    if not isinstance(values, Mapping) or (not values and not allow_empty):
        raise ScientificWorldModelError(f"{name} must be a {'possibly empty ' if allow_empty else 'non-empty '}mapping")
    result: dict[str, float] = {}
    for key, value in values.items():
        if not isinstance(key, str) or not key.strip():
            raise ScientificWorldModelError(f"{name} keys must be non-empty strings")
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ScientificWorldModelError(f"{name}.{key} must be numeric")
        number = float(value)
        if not math.isfinite(number):
            raise ScientificWorldModelError(f"{name}.{key} must be finite")
        result[key] = number
    return result


def _same_keys(name: str, actual: set[str], expected: set[str]) -> None:
    if actual != expected:
        raise ScientificWorldModelError(
            f"{name} keys must match exactly; missing={sorted(expected - actual)}, "
            f"extra={sorted(actual - expected)}"
        )


@dataclass(frozen=True)
class LinearTransitionModel:
    """Declared affine state transition: x'[i] = b[i] + sum_j A[i,j]x[j] + sum_k B[i,k]u[k]."""

    model_id: str
    version: str
    state_variables: tuple[str, ...]
    action_variables: tuple[str, ...]
    coefficients: Mapping[str, Mapping[str, float]]
    intercept: Mapping[str, float]
    process_noise_std: Mapping[str, float]

    def validate(self) -> None:
        if not isinstance(self.model_id, str) or not self.model_id.strip():
            raise ScientificWorldModelError("model_id must be a non-empty string")
        if not isinstance(self.version, str) or not self.version.strip():
            raise ScientificWorldModelError("version must be a non-empty string")
        if not self.state_variables or len(set(self.state_variables)) != len(self.state_variables):
            raise ScientificWorldModelError("state_variables must be non-empty and unique")
        if len(set(self.action_variables)) != len(self.action_variables):
            raise ScientificWorldModelError("action_variables must be unique")
        if any(not isinstance(k, str) or not k.strip() for k in self.state_variables + self.action_variables):
            raise ScientificWorldModelError("variable names must be non-empty strings")
        if set(self.state_variables) & set(self.action_variables):
            raise ScientificWorldModelError("state and action variable names must be disjoint")
        outputs = set(self.state_variables)
        _same_keys("coefficients", set(self.coefficients), outputs)
        _same_keys("intercept", set(self.intercept), outputs)
        _same_keys("process_noise_std", set(self.process_noise_std), outputs)
        inputs = set(self.state_variables) | set(self.action_variables)
        for output, row in self.coefficients.items():
            values = _finite_map(f"coefficients.{output}", row)
            _same_keys(f"coefficients.{output}", set(values), inputs)
        _finite_map("intercept", self.intercept)
        noise = _finite_map("process_noise_std", self.process_noise_std)
        if any(value < 0 for value in noise.values()):
            raise ScientificWorldModelError("process noise standard deviations must be non-negative")

    def predict(self, state: Mapping[str, Any], action: Mapping[str, Any]) -> dict[str, float]:
        self.validate()
        x = _finite_map("state", state)
        u = _finite_map("action", action, allow_empty=True)
        _same_keys("state", set(x), set(self.state_variables))
        _same_keys("action", set(u), set(self.action_variables))
        return {
            output: float(self.intercept[output]) + sum(
                float(weight) * (x[name] if name in x else u[name])
                for name, weight in self.coefficients[output].items()
            )
            for output in self.state_variables
        }


@dataclass(frozen=True)
class TransitionObservation:
    """One observed transition used for predictive evaluation."""

    transition_id: str
    state: Mapping[str, float]
    action: Mapping[str, float]
    observed_next_state: Mapping[str, float]


def evaluate_competing_models(
    models: Sequence[LinearTransitionModel],
    observations: Sequence[TransitionObservation],
) -> dict[str, Any]:
    """Compare declared models on the same observations using descriptive MAE."""
    if not models or not observations:
        raise ScientificWorldModelError("models and observations must both be non-empty")
    ids = [model.model_id for model in models]
    if len(set(ids)) != len(ids):
        raise ScientificWorldModelError("model_id values must be unique")
    transition_ids = [item.transition_id for item in observations]
    if len(set(transition_ids)) != len(transition_ids):
        raise ScientificWorldModelError("transition_id values must be unique")
    scores = []
    for model in models:
        model.validate()
        errors: list[float] = []
        for item in observations:
            predicted = model.predict(item.state, item.action)
            observed = _finite_map("observed_next_state", item.observed_next_state)
            _same_keys("observed_next_state", set(observed), set(predicted))
            errors.extend(abs(predicted[key] - observed[key]) for key in predicted)
        scores.append({
            "model_id": model.model_id,
            "version": model.version,
            "mean_absolute_error": sum(errors) / len(errors),
            "evaluated_feature_count": len(errors),
        })
    ranked = sorted(scores, key=lambda item: (item["mean_absolute_error"], item["model_id"]))
    return {
        "schema": "imia.scientific-world-model-comparison/1.0",
        "ranking": ranked,
        "observation_count": len(observations),
        "interpretation": "Descriptive predictive comparison on supplied observations; not causal or scientific model validation.",
    }


def run_counterfactuals(
    model: LinearTransitionModel,
    initial_state: Mapping[str, float],
    interventions: Mapping[str, Mapping[str, float]],
) -> dict[str, Any]:
    """Predict alternate action scenarios from an identical declared initial state."""
    if not interventions:
        raise ScientificWorldModelError("at least one intervention is required")
    baseline = _finite_map("initial_state", initial_state)
    scenarios = []
    for name, action in interventions.items():
        if not isinstance(name, str) or not name.strip():
            raise ScientificWorldModelError("intervention names must be non-empty strings")
        scenarios.append({
            "intervention": name,
            "action": _finite_map(f"interventions.{name}", action, allow_empty=True),
            "predicted_next_state": model.predict(baseline, action),
        })
    return {
        "schema": "imia.counterfactual-prediction/1.0",
        "model_id": model.model_id,
        "model_version": model.version,
        "initial_state": baseline,
        "scenarios": scenarios,
        "status": "MODEL_CONDITIONAL_PREDICTIONS",
        "limitations": [
            "Scenarios are model-conditional predictions, not observed counterfactual outcomes.",
            "Causal interpretation requires intervention validity, identification assumptions, and suitable data.",
            "No claim is made that the declared transition model represents the physical system.",
        ],
    }


def simulate_uncertainty(
    models: Sequence[LinearTransitionModel],
    state: Mapping[str, float],
    action: Mapping[str, float],
    *,
    samples: int = 1000,
    seed: int = 0,
) -> dict[str, Any]:
    """Monte Carlo predictive distribution with model disagreement and process noise.

    Models are sampled uniformly. Within-model variance estimates declared process
    noise; between-model variance estimates disagreement among the supplied models.
    These are conditional descriptive quantities, not calibrated confidence intervals.
    """
    if not models:
        raise ScientificWorldModelError("at least one model is required")
    if isinstance(samples, bool) or not isinstance(samples, int) or samples < 2:
        raise ScientificWorldModelError("samples must be an integer >= 2")
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise ScientificWorldModelError("seed must be an integer")
    model_ids = [model.model_id for model in models]
    if len(set(model_ids)) != len(model_ids):
        raise ScientificWorldModelError("model_id values must be unique")
    predictions = [model.predict(state, action) for model in models]
    keys = set(predictions[0])
    if any(set(prediction) != keys for prediction in predictions):
        raise ScientificWorldModelError("all models must predict the same state variables")
    if any(set(model.state_variables) != keys for model in models):
        raise ScientificWorldModelError("all models must use the same state variables")
    rng = random.Random(seed)
    draws: dict[str, list[float]] = {key: [] for key in keys}
    within: dict[str, float] = {}
    between: dict[str, float] = {}
    for key in keys:
        means = [prediction[key] for prediction in predictions]
        within[key] = sum(model.process_noise_std[key] ** 2 for model in models) / len(models)
        center = sum(means) / len(means)
        between[key] = sum((value - center) ** 2 for value in means) / len(means)
    for _ in range(samples):
        index = rng.randrange(len(models))
        model = models[index]
        mean = predictions[index]
        for key in keys:
            draws[key].append(rng.gauss(mean[key], model.process_noise_std[key]))
    summary = {}
    for key, values in draws.items():
        ordered = sorted(values)
        avg = sum(values) / samples
        variance = sum((value - avg) ** 2 for value in values) / samples
        summary[key] = {
            "mean": avg,
            "standard_deviation": math.sqrt(variance),
            "p05": ordered[int(0.05 * (samples - 1))],
            "median": ordered[int(0.50 * (samples - 1))],
            "p95": ordered[int(0.95 * (samples - 1))],
            "between_model_variance": between[key],
            "within_model_process_variance": within[key],
            "total_variance_decomposition": between[key] + within[key],
        }
    return {
        "schema": "imia.uncertainty-aware-simulation/1.0",
        "sample_count": samples,
        "seed": seed,
        "model_ids": model_ids,
        "features": summary,
        "uncertainty_semantics": {
            "between_model_variance": "Disagreement among supplied model means.",
            "within_model_process_variance": "Average declared process-noise variance.",
            "intervals": "Empirical predictive quantiles under uniform model selection and Gaussian process-noise assumptions.",
        },
        "limitations": [
            "No calibration is inferred from these samples.",
            "Uniform model selection is a declared computational convention, not posterior model probability.",
            "Results are conditional on supplied models, coefficients, and noise assumptions.",
            "Unmodeled dynamics, parameter uncertainty, data uncertainty, and structural misspecification are not automatically captured.",
        ],
    }
