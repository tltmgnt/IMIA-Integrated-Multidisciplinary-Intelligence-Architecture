"""JEPA-inspired action-conditioned latent world model.

This is a small research baseline, not a reproduction of LeCun's full JEPA
proposal. It learns an online observation encoder and an action-conditioned
predictor against a stop-gradient EMA target encoder. It predicts latent
representations, not pixel reconstructions or verified physical states.
"""
from __future__ import annotations

import hashlib
import math
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


class WorldModelTrainingError(ValueError):
    """Raised when model configuration or training batches are invalid."""


@dataclass(frozen=True)
class WorldModelConfig:
    observation_dim: int
    action_dim: int
    latent_dim: int = 32
    hidden_dim: int = 128
    ema_decay: float = 0.99
    learning_rate: float = 1e-3

    def validate(self) -> None:
        for name in ("observation_dim", "action_dim", "latent_dim", "hidden_dim"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
                raise WorldModelTrainingError(f"{name} must be a positive integer")
        if not 0.0 < self.ema_decay < 1.0:
            raise WorldModelTrainingError("ema_decay must be strictly between 0 and 1")
        if not math.isfinite(self.learning_rate) or self.learning_rate <= 0:
            raise WorldModelTrainingError("learning_rate must be finite and positive")


def _torch():
    try:
        import torch
        from torch import nn
    except ImportError as exc:
        raise ImportError(
            "The JEPA-inspired engine requires PyTorch. Install with "
            "'pip install imia-omega[world-model]'."
        ) from exc
    return torch, nn


def _finite_batch(torch, value: Any, name: str, width: int):
    if not isinstance(value, torch.Tensor):
        raise WorldModelTrainingError(f"{name} must be a torch.Tensor")
    if value.ndim != 2 or value.shape[1] != width or value.shape[0] == 0:
        raise WorldModelTrainingError(
            f"{name} must have shape (batch, {width}) with a non-empty batch"
        )
    if not torch.is_floating_point(value) or not torch.isfinite(value).all().item():
        raise WorldModelTrainingError(f"{name} must contain finite floating-point values")
    return value


class JEPAInspiredWorldModel:
    """EMA-target latent predictor with explicit action conditioning."""

    def __init__(self, config: WorldModelConfig, *, seed: int = 0, device: str = "cpu"):
        config.validate()
        torch, nn = _torch()
        self.torch = torch
        self.config = config
        self.device = torch.device(device)
        torch.manual_seed(seed)

        def encoder():
            return nn.Sequential(
                nn.Linear(config.observation_dim, config.hidden_dim),
                nn.GELU(),
                nn.Linear(config.hidden_dim, config.latent_dim),
                nn.LayerNorm(config.latent_dim),
            )

        self.encoder = encoder().to(self.device)
        self.target_encoder = encoder().to(self.device)
        self.target_encoder.load_state_dict(self.encoder.state_dict())
        self.target_encoder.requires_grad_(False)
        self.predictor = nn.Sequential(
            nn.Linear(config.latent_dim + config.action_dim, config.hidden_dim),
            nn.GELU(),
            nn.Linear(config.hidden_dim, config.latent_dim),
        ).to(self.device)
        self.optimizer = torch.optim.Adam(
            list(self.encoder.parameters()) + list(self.predictor.parameters()),
            lr=config.learning_rate,
        )
        self.training_steps = 0

    def _batch(self, observations, actions, next_observations):
        torch = self.torch
        obs = _finite_batch(torch, observations, "observations", self.config.observation_dim)
        act = _finite_batch(torch, actions, "actions", self.config.action_dim)
        nxt = _finite_batch(
            torch, next_observations, "next_observations", self.config.observation_dim
        )
        if obs.shape[0] != act.shape[0] or obs.shape[0] != nxt.shape[0]:
            raise WorldModelTrainingError("observations, actions, and targets need equal batches")
        return obs.to(self.device), act.to(self.device), nxt.to(self.device)

    def predict_latent(self, observations, actions):
        """Predict the next abstract representation, without claiming physical state."""
        torch = self.torch
        obs = _finite_batch(torch, observations, "observations", self.config.observation_dim)
        act = _finite_batch(torch, actions, "actions", self.config.action_dim)
        if obs.shape[0] != act.shape[0]:
            raise WorldModelTrainingError("observations and actions need equal batches")
        self.encoder.eval()
        self.predictor.eval()
        with torch.no_grad():
            prediction = self.predictor(
                torch.cat((self.encoder(obs.to(self.device)), act.to(self.device)), dim=1)
            )
        return prediction.cpu()

    def train_step(self, observations, actions, next_observations) -> dict[str, float]:
        """One gradient step; the target encoder is stop-gradient and EMA-updated."""
        torch = self.torch
        obs, act, nxt = self._batch(observations, actions, next_observations)
        self.encoder.train()
        self.predictor.train()
        self.optimizer.zero_grad(set_to_none=True)
        context = self.encoder(obs)
        prediction = self.predictor(torch.cat((context, act), dim=1))
        with torch.no_grad():
            target = self.target_encoder(nxt)
        loss = 1.0 - torch.nn.functional.cosine_similarity(
            prediction, target, dim=1
        ).mean()
        if not torch.isfinite(loss).item():
            raise WorldModelTrainingError("non-finite training loss")
        loss.backward()
        self.optimizer.step()
        self._update_target_encoder()
        self.training_steps += 1
        return {"loss": float(loss.detach().cpu()), "training_steps": self.training_steps}

    def _update_target_encoder(self) -> None:
        decay = self.config.ema_decay
        with self.torch.no_grad():
            for target, online in zip(
                self.target_encoder.parameters(), self.encoder.parameters()
            ):
                target.mul_(decay).add_(online, alpha=1.0 - decay)

    def evaluate(self, observations, actions, next_observations) -> dict[str, float]:
        """Evaluate latent alignment on caller-supplied held-out data; no parameter updates."""
        torch = self.torch
        obs, act, nxt = self._batch(observations, actions, next_observations)
        self.encoder.eval()
        self.predictor.eval()
        self.target_encoder.eval()
        with torch.no_grad():
            predicted = self.predictor(torch.cat((self.encoder(obs), act), dim=1))
            target = self.target_encoder(nxt)
            cosine = torch.nn.functional.cosine_similarity(predicted, target, dim=1)
            mse = torch.mean((predicted - target) ** 2)
        return {
            "mean_cosine_similarity": float(cosine.mean().cpu()),
            "latent_mse": float(mse.cpu()),
            "sample_count": int(obs.shape[0]),
            "training_steps": self.training_steps,
            "interpretation": "Held-out latent alignment only; not physical or causal validation.",
        }


    def action_ablation(self, observations, actions, next_observations) -> dict[str, Any]:
        """Compare action-conditioned prediction with a zero-action ablation.

        This measures predictive contribution only; it is not causal identification.
        """
        torch = self.torch
        obs, act, nxt = self._batch(observations, actions, next_observations)
        conditioned = self.evaluate(obs, act, nxt)
        ablated = self.evaluate(obs, torch.zeros_like(act), nxt)
        improvement = ablated["latent_mse"] - conditioned["latent_mse"]
        return {
            "action_conditioned": conditioned,
            "action_ablated": ablated,
            "latent_mse_improvement": improvement,
            "action_conditioning_improves_prediction": improvement > 0.0,
            "interpretation": "Predictive ablation only; not causal identification or physical validation.",
        }

    def assurance_record(self, held_out_metrics: dict[str, Any]) -> dict[str, Any]:
        """Package evaluate() metrics in the optional ResearchOS model_run contract."""
        if self.training_steps <= 0:
            raise WorldModelTrainingError("train the model before creating an assurance record")
        if not isinstance(held_out_metrics, dict):
            raise WorldModelTrainingError("held_out_metrics must be a mapping")
        cosine = held_out_metrics.get("mean_cosine_similarity")
        mse = held_out_metrics.get("latent_mse")
        count = held_out_metrics.get("sample_count")
        if (
            isinstance(cosine, bool) or not isinstance(cosine, (int, float))
            or not math.isfinite(cosine) or not -1.0 <= cosine <= 1.0
        ):
            raise WorldModelTrainingError("mean_cosine_similarity must be finite and in [-1, 1]")
        if (
            isinstance(mse, bool) or not isinstance(mse, (int, float))
            or not math.isfinite(mse) or mse < 0
        ):
            raise WorldModelTrainingError("latent_mse must be finite and non-negative")
        if isinstance(count, bool) or not isinstance(count, int) or count <= 0:
            raise WorldModelTrainingError("sample_count must be a positive integer")
        return {
            "engine_schema": "imia.jepa-inspired-world-model/1.0",
            "training_steps": self.training_steps,
            "observation_dim": self.config.observation_dim,
            "action_dim": self.config.action_dim,
            "latent_dim": self.config.latent_dim,
            "held_out_metrics": {
                "mean_cosine_similarity": float(cosine),
                "latent_mse": float(mse),
                "sample_count": count,
            },
        }

    def save_checkpoint(self, path: str | Path) -> dict[str, str]:
        """Save model/config metadata and return the SHA-256 of the exact checkpoint bytes."""
        torch = self.torch
        destination = Path(path)
        destination.parent.mkdir(parents=True, exist_ok=True)
        torch.save(
            {
                "schema": "imia.jepa-inspired-world-model/1.0",
                "config": asdict(self.config),
                "training_steps": self.training_steps,
                "encoder": self.encoder.state_dict(),
                "target_encoder": self.target_encoder.state_dict(),
                "predictor": self.predictor.state_dict(),
            },
            destination,
        )
        digest = hashlib.sha256(destination.read_bytes()).hexdigest()
        return {"path": str(destination), "sha256": digest}

    @classmethod
    def load_checkpoint(cls, path: str | Path, *, device: str = "cpu"):
        torch, _ = _torch()
        payload = torch.load(path, map_location=device, weights_only=True)
        if payload.get("schema") != "imia.jepa-inspired-world-model/1.0":
            raise WorldModelTrainingError("unsupported checkpoint schema")
        model = cls(WorldModelConfig(**payload["config"]), device=device)
        model.encoder.load_state_dict(payload["encoder"])
        model.target_encoder.load_state_dict(payload["target_encoder"])
        model.predictor.load_state_dict(payload["predictor"])
        model.training_steps = int(payload["training_steps"])
        return model
