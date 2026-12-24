"""A small, dependency-free JEPA-inspired latent world-model baseline.

The online encoder maps observations to latent vectors. A predictor estimates the
next target-encoder latent from the current online latent and action. The target
encoder is updated by exponential moving average and is never gradient-updated.

This is an educational linear baseline, not Yann LeCun's JEPA implementation:
there is no perceptual backbone, nonlinear hierarchy, masking objective, large-scale
pretraining, or claim of physical understanding.
"""
from __future__ import annotations

import hashlib
import json
import math
import random
from collections.abc import Mapping, Sequence
from typing import Any


class WorldModelTrainingError(ValueError):
    """Invalid training data, configuration, or model state."""


def _vector(value: Any, name: str, expected: int | None = None) -> list[float]:
    if not isinstance(value, (list, tuple)) or not value:
        raise WorldModelTrainingError(f"{name} must be a non-empty numeric vector")
    result: list[float] = []
    for item in value:
        if isinstance(item, bool) or not isinstance(item, (int, float)):
            raise WorldModelTrainingError(f"{name} must contain only numbers")
        number = float(item)
        if not math.isfinite(number):
            raise WorldModelTrainingError(f"{name} must contain only finite numbers")
        result.append(number)
    if expected is not None and len(result) != expected:
        raise WorldModelTrainingError(f"{name} dimension must equal {expected}")
    return result


def _matrix(rows: int, columns: int, rng: random.Random) -> list[list[float]]:
    scale = 1.0 / math.sqrt(max(1, columns))
    return [[rng.uniform(-scale, scale) for _ in range(columns)] for _ in range(rows)]


def _linear(weights: list[list[float]], bias: list[float], values: list[float]) -> list[float]:
    return [
        sum(weight * value for weight, value in zip(row, values)) + bias[index]
        for index, row in enumerate(weights)
    ]


def _ema(target: list[list[float]], online: list[list[float]], decay: float) -> None:
    for row_index, row in enumerate(target):
        for column_index, value in enumerate(row):
            row[column_index] = decay * value + (1.0 - decay) * online[row_index][column_index]


def _cosine(left: list[float], right: list[float]) -> float:
    numerator = sum(a * b for a, b in zip(left, right))
    left_norm = math.sqrt(sum(a * a for a in left))
    right_norm = math.sqrt(sum(b * b for b in right))
    if left_norm == 0.0 or right_norm == 0.0:
        return 0.0
    return numerator / (left_norm * right_norm)


class LinearJEPAWorldModel:
    """Train an action-conditioned predictor in a moving target latent space."""

    engine_schema = "imia.jepa-inspired-world-model/1.0"

    def __init__(
        self,
        observation_dim: int,
        action_dim: int,
        latent_dim: int,
        *,
        seed: int = 7,
    ) -> None:
        dimensions = (observation_dim, action_dim, latent_dim)
        if any(isinstance(item, bool) or not isinstance(item, int) or item <= 0 for item in dimensions):
            raise WorldModelTrainingError("all dimensions must be positive integers")
        self.observation_dim = observation_dim
        self.action_dim = action_dim
        self.latent_dim = latent_dim
        self.seed = seed
        rng = random.Random(seed)
        self.encoder = _matrix(latent_dim, observation_dim, rng)
        self.encoder_bias = [0.0] * latent_dim
        self.target_encoder = [row[:] for row in self.encoder]
        self.target_encoder_bias = self.encoder_bias[:]
        self.predictor = _matrix(latent_dim, latent_dim + action_dim, rng)
        self.predictor_bias = [0.0] * latent_dim
        self.training_steps = 0

    def encode(self, observation: Sequence[float]) -> list[float]:
        values = _vector(observation, "observation", self.observation_dim)
        return _linear(self.encoder, self.encoder_bias, values)

    def encode_target(self, next_observation: Sequence[float]) -> list[float]:
        values = _vector(next_observation, "next_observation", self.observation_dim)
        return _linear(self.target_encoder, self.target_encoder_bias, values)

    def predict_latent(
        self, observation: Sequence[float], action: Sequence[float]
    ) -> list[float]:
        state = self.encode(observation)
        action_values = _vector(action, "action", self.action_dim)
        return _linear(self.predictor, self.predictor_bias, state + action_values)

    def train(
        self,
        samples: Sequence[Mapping[str, Any]],
        *,
        epochs: int = 100,
        learning_rate: float = 0.01,
        ema_decay: float = 0.99,
    ) -> dict[str, Any]:
        if isinstance(samples, (str, bytes)) or not isinstance(samples, Sequence) or not samples:
            raise WorldModelTrainingError("samples must be a non-empty sequence")
        if isinstance(epochs, bool) or not isinstance(epochs, int) or epochs <= 0:
            raise WorldModelTrainingError("epochs must be a positive integer")
        if not math.isfinite(learning_rate) or learning_rate <= 0:
            raise WorldModelTrainingError("learning_rate must be finite and positive")
        if not math.isfinite(ema_decay) or not 0.0 <= ema_decay < 1.0:
            raise WorldModelTrainingError("ema_decay must be in [0, 1)")
        prepared = []
        for index, sample in enumerate(samples):
            if not isinstance(sample, Mapping):
                raise WorldModelTrainingError(f"sample {index} must be an object")
            prepared.append((
                _vector(sample.get("observation"), "observation", self.observation_dim),
                _vector(sample.get("action"), "action", self.action_dim),
                _vector(sample.get("next_observation"), "next_observation", self.observation_dim),
            ))

        initial = self._mean_loss(prepared)
        for _ in range(epochs):
            for observation, action, next_observation in prepared:
                latent = _linear(self.encoder, self.encoder_bias, observation)
                target = _linear(self.target_encoder, self.target_encoder_bias, next_observation)
                joined = latent + action
                prediction = _linear(self.predictor, self.predictor_bias, joined)
                gradient_prediction = [
                    2.0 * (prediction[i] - target[i]) / self.latent_dim
                    for i in range(self.latent_dim)
                ]
                gradient_joined = [
                    sum(self.predictor[i][j] * gradient_prediction[i] for i in range(self.latent_dim))
                    for j in range(self.latent_dim + self.action_dim)
                ]

                for i in range(self.latent_dim):
                    for j in range(self.latent_dim + self.action_dim):
                        self.predictor[i][j] -= learning_rate * gradient_prediction[i] * joined[j]
                    self.predictor_bias[i] -= learning_rate * gradient_prediction[i]

                for i in range(self.latent_dim):
                    for j in range(self.observation_dim):
                        self.encoder[i][j] -= learning_rate * gradient_joined[i] * observation[j]
                    self.encoder_bias[i] -= learning_rate * gradient_joined[i]

                _ema(self.target_encoder, self.encoder, ema_decay)
                for i in range(self.latent_dim):
                    self.target_encoder_bias[i] = (
                        ema_decay * self.target_encoder_bias[i]
                        + (1.0 - ema_decay) * self.encoder_bias[i]
                    )
                self.training_steps += 1

        final = self._mean_loss(prepared)
        return {
            "engine_schema": self.engine_schema,
            "training_steps": self.training_steps,
            "epochs": epochs,
            "sample_count": len(prepared),
            "initial_latent_mse": initial,
            "final_latent_mse": final,
            "training_loss_decreased": final < initial,
            "ema_decay": ema_decay,
            "learning_rate": learning_rate,
            "interpretation": "Training-set diagnostic only; evaluate on untouched held-out data.",
        }

    def evaluate(self, samples: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
        if isinstance(samples, (str, bytes)) or not isinstance(samples, Sequence) or not samples:
            raise WorldModelTrainingError("held-out samples must be a non-empty sequence")
        squared_errors: list[float] = []
        similarities: list[float] = []
        for index, sample in enumerate(samples):
            if not isinstance(sample, Mapping):
                raise WorldModelTrainingError(f"sample {index} must be an object")
            observation = _vector(sample.get("observation"), "observation", self.observation_dim)
            action = _vector(sample.get("action"), "action", self.action_dim)
            next_observation = _vector(
                sample.get("next_observation"), "next_observation", self.observation_dim
            )
            predicted = _linear(
                self.predictor,
                self.predictor_bias,
                _linear(self.encoder, self.encoder_bias, observation) + action,
            )
            target = _linear(self.target_encoder, self.target_encoder_bias, next_observation)
            squared_errors.extend((predicted[i] - target[i]) ** 2 for i in range(self.latent_dim))
            similarities.append(_cosine(predicted, target))
        return {
            "engine_schema": self.engine_schema,
            "latent_mse": sum(squared_errors) / len(squared_errors),
            "mean_cosine_similarity": sum(similarities) / len(similarities),
            "sample_count": len(samples),
            "split_requirement": "Caller must supply a frozen validation, test, or OOD split.",
            "interpretation": "Representation-space predictive metrics; not physical-state accuracy or causal proof.",
        }

    def action_ablation(self, samples: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
        """Compare action-conditioned predictions with zero-action predictions."""
        conditioned_errors: list[float] = []
        ablated_errors: list[float] = []
        for sample in samples:
            observation = _vector(sample.get("observation"), "observation", self.observation_dim)
            action = _vector(sample.get("action"), "action", self.action_dim)
            next_observation = _vector(
                sample.get("next_observation"), "next_observation", self.observation_dim
            )
            target = _linear(self.target_encoder, self.target_encoder_bias, next_observation)
            current = _linear(self.encoder, self.encoder_bias, observation)
            conditioned = _linear(self.predictor, self.predictor_bias, current + action)
            ablated = _linear(
                self.predictor, self.predictor_bias, current + [0.0] * self.action_dim
            )
            conditioned_errors.extend((conditioned[i] - target[i]) ** 2 for i in range(self.latent_dim))
            ablated_errors.extend((ablated[i] - target[i]) ** 2 for i in range(self.latent_dim))
        if not conditioned_errors:
            raise WorldModelTrainingError("ablation requires at least one sample")
        conditioned_mse = sum(conditioned_errors) / len(conditioned_errors)
        ablated_mse = sum(ablated_errors) / len(ablated_errors)
        return {
            "action_conditioned_latent_mse": conditioned_mse,
            "action_ablated_latent_mse": ablated_mse,
            "mae_improvement": ablated_mse - conditioned_mse,
            "action_conditioning_improves_prediction": conditioned_mse < ablated_mse,
            "interpretation": "Predictive ablation only; not causal identification.",
        }

    def state_dict(self) -> dict[str, Any]:
        return {
            "engine_schema": self.engine_schema,
            "observation_dim": self.observation_dim,
            "action_dim": self.action_dim,
            "latent_dim": self.latent_dim,
            "seed": self.seed,
            "training_steps": self.training_steps,
            "encoder": self.encoder,
            "encoder_bias": self.encoder_bias,
            "target_encoder": self.target_encoder,
            "target_encoder_bias": self.target_encoder_bias,
            "predictor": self.predictor,
            "predictor_bias": self.predictor_bias,
        }

    def model_sha256(self) -> str:
        payload = json.dumps(self.state_dict(), sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    def assurance_record(self, held_out_metrics: Mapping[str, Any]) -> dict[str, Any]:
        """Build the typed model_run payload expected by ResearchOS.

        Metrics must come from evaluate() on a caller-frozen held-out split.
        This method packages reported values; it does not authenticate the split.
        """
        required = {"mean_cosine_similarity", "latent_mse", "sample_count"}
        if not isinstance(held_out_metrics, Mapping) or not required.issubset(held_out_metrics):
            raise WorldModelTrainingError("held_out_metrics is missing required fields")
        cosine = held_out_metrics["mean_cosine_similarity"]
        mse = held_out_metrics["latent_mse"]
        count = held_out_metrics["sample_count"]
        if (
            isinstance(cosine, bool) or not isinstance(cosine, (int, float))
            or not math.isfinite(cosine) or not -1.0 <= cosine <= 1.0
        ):
            raise WorldModelTrainingError("mean_cosine_similarity must be finite and in [-1, 1]")
        if isinstance(mse, bool) or not isinstance(mse, (int, float)) or not math.isfinite(mse) or mse < 0:
            raise WorldModelTrainingError("latent_mse must be finite and non-negative")
        if isinstance(count, bool) or not isinstance(count, int) or count <= 0:
            raise WorldModelTrainingError("sample_count must be a positive integer")
        return {
            "engine_schema": self.engine_schema,
            "training_steps": self.training_steps,
            "observation_dim": self.observation_dim,
            "action_dim": self.action_dim,
            "latent_dim": self.latent_dim,
            "held_out_metrics": {
                "mean_cosine_similarity": float(cosine),
                "latent_mse": float(mse),
                "sample_count": count,
            },
            "model_sha256": self.model_sha256(),
        }

    def _mean_loss(self, samples: Sequence[tuple[list[float], list[float], list[float]]]) -> float:
        losses = []
        for observation, action, next_observation in samples:
            prediction = _linear(
                self.predictor,
                self.predictor_bias,
                _linear(self.encoder, self.encoder_bias, observation) + action,
            )
            target = _linear(self.target_encoder, self.target_encoder_bias, next_observation)
            losses.extend((prediction[i] - target[i]) ** 2 for i in range(self.latent_dim))
        return sum(losses) / len(losses)
