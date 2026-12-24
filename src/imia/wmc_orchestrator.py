"""Orchestrate the six World Model Challenge campaigns without overclaiming.

WMC-01 and WMC-02 currently have an executable JEPA-inspired predictive baseline.
WMC-03..06 remain explicit blocked records until their distinct causal, planning,
continual-learning, and discovery protocols are implemented.
"""
from __future__ import annotations

import hashlib
import json
import math
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from imia.jepa_world_model import JEPAInspiredWorldModel, WorldModelConfig
from imia.wmc03_causal import evaluate_wmc03

CAMPAIGNS = {
    "WMC-01": "State representation and next-state prediction",
    "WMC-02": "Action-conditioned consequence prediction",
    "WMC-03": "Causal intervention design and identification",
    "WMC-04": "Long-horizon and hierarchical planning",
    "WMC-05": "Continual learning, adaptation, and forgetting",
    "WMC-06": "Autonomous scientific discovery and independent reproduction",
}
EXECUTABLE_CAMPAIGNS = frozenset({"WMC-01", "WMC-02"})
SCHEMA = "imia.wmc-six-campaign-run/1.0"


class CampaignOrchestrationError(ValueError):
    """Raised when campaign inputs, splits, or run settings are invalid."""


def _canonical_digest(value: Any) -> str:
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(payload.encode()).hexdigest()


def _torch():
    try:
        import torch
    except ImportError as exc:
        raise ImportError(
            "WMC orchestration requires PyTorch; install 'imia-omega[world-model]'."
        ) from exc
    return torch


def _tensor_digest(tensor) -> str:
    torch = _torch()
    data = tensor.detach().to("cpu").contiguous()
    raw = bytes(data.view(torch.uint8).reshape(-1).tolist())
    header = f"{data.dtype}|{tuple(data.shape)}|".encode()
    return hashlib.sha256(header + raw).hexdigest()


def _validate_dataset(campaign_id: str, dataset: Mapping[str, Any], config: WorldModelConfig):
    torch = _torch()
    if not isinstance(dataset, Mapping):
        raise CampaignOrchestrationError(f"{campaign_id} dataset must be an object")
    required = {"train", "validation", "test", "split_ids"}
    missing = required - set(dataset)
    if missing:
        raise CampaignOrchestrationError(
            f"{campaign_id} dataset missing: {', '.join(sorted(missing))}"
        )
    split_ids = dataset["split_ids"]
    if not isinstance(split_ids, Mapping) or set(split_ids) != {"train", "validation", "test"}:
        raise CampaignOrchestrationError(
            f"{campaign_id} split_ids must define train, validation, and test"
        )
    normalized = {}
    all_ids = []
    for split in ("train", "validation", "test"):
        batch = dataset[split]
        if not isinstance(batch, Mapping) or not {
            "observations", "actions", "next_observations"
        }.issubset(batch):
            raise CampaignOrchestrationError(f"{campaign_id}.{split} batch is incomplete")
        obs = batch["observations"]
        actions = batch["actions"]
        next_obs = batch["next_observations"]
        expected = (
            ("observations", obs, config.observation_dim),
            ("actions", actions, config.action_dim),
            ("next_observations", next_obs, config.observation_dim),
        )
        for name, value, width in expected:
            if not isinstance(value, torch.Tensor):
                raise CampaignOrchestrationError(f"{campaign_id}.{split}.{name} must be tensor")
            if value.ndim != 2 or value.shape[0] == 0 or value.shape[1] != width:
                raise CampaignOrchestrationError(
                    f"{campaign_id}.{split}.{name} must have shape (n, {width})"
                )
            if not torch.is_floating_point(value) or not torch.isfinite(value).all().item():
                raise CampaignOrchestrationError(
                    f"{campaign_id}.{split}.{name} must be finite floating-point data"
                )
        if not (obs.shape[0] == actions.shape[0] == next_obs.shape[0]):
            raise CampaignOrchestrationError(f"{campaign_id}.{split} batch sizes differ")
        ids = split_ids[split]
        if (
            not isinstance(ids, Sequence) or isinstance(ids, (str, bytes)) or not ids
            or any(not isinstance(item, str) or not item.strip() for item in ids)
        ):
            raise CampaignOrchestrationError(
                f"{campaign_id}.split_ids.{split} must be non-empty string identifiers"
            )
        if len(ids) != obs.shape[0] or len(set(ids)) != len(ids):
            raise CampaignOrchestrationError(
                f"{campaign_id}.{split} identifiers must be unique and match batch size"
            )
        normalized[split] = {
            "observations": obs.detach().cpu(),
            "actions": actions.detach().cpu(),
            "next_observations": next_obs.detach().cpu(),
            "split_ids": list(ids),
        }
        all_ids.extend(ids)
    if len(all_ids) != len(set(all_ids)):
        raise CampaignOrchestrationError(
            f"{campaign_id} split identifiers overlap; refusing possible data leakage"
        )
    digest_payload = {
        split: {
            "observations": _tensor_digest(normalized[split]["observations"]),
            "actions": _tensor_digest(normalized[split]["actions"]),
            "next_observations": _tensor_digest(normalized[split]["next_observations"]),
            "split_ids": normalized[split]["split_ids"],
        }
        for split in ("train", "validation", "test")
    }
    return normalized, _canonical_digest(digest_payload)


def _mean_std(values: list[float]) -> dict[str, float]:
    mean = sum(values) / len(values)
    variance = sum((value - mean) ** 2 for value in values) / len(values)
    return {"mean": mean, "population_std": math.sqrt(variance)}


def _blocked_campaign(
    campaign_id: str, campaign_title: str, reason: str
) -> dict[str, Any]:
    return {
        "campaign_id": campaign_id,
        "title": campaign_title,
        "execution_status": "BLOCKED",
        "acceptance_status": "NOT_EVALUATED",
        "blockers": [reason],
        "solution_or_scientific_claim": False,
    }


def run_wmc_campaigns(
    datasets: Mapping[str, Mapping[str, Any]],
    output_dir: str | Path,
    *,
    config: WorldModelConfig,
    seeds: Sequence[int] = (11, 29, 47),
    training_steps: int = 100,
    device: str = "cpu",
    causal_trials: Mapping[str, Mapping[str, Any]] | None = None,
) -> dict[str, Any]:
    """Run implemented predictive campaigns and emit blocked records for the rest.

    Dataset values contain train/validation/test mappings with observations,
    actions, next_observations tensors and split_ids for each partition.
    Only WMC-01 and WMC-02 are currently executable. Other campaigns are not
    silently approximated by a prediction benchmark.
    """
    config.validate()
    if not isinstance(datasets, Mapping):
        raise CampaignOrchestrationError("datasets must be a campaign mapping")
    unknown = set(datasets) - set(CAMPAIGNS)
    if unknown:
        raise CampaignOrchestrationError(f"unknown campaigns: {', '.join(sorted(unknown))}")
    if (
        not isinstance(training_steps, int) or isinstance(training_steps, bool)
        or training_steps <= 0
    ):
        raise CampaignOrchestrationError("training_steps must be a positive integer")
    if (
        not isinstance(seeds, Sequence) or isinstance(seeds, (str, bytes)) or not seeds
        or any(not isinstance(seed, int) or isinstance(seed, bool) for seed in seeds)
        or len(set(seeds)) != len(seeds)
    ):
        raise CampaignOrchestrationError("seeds must be a non-empty sequence of unique integers")

    root = Path(output_dir)
    root.mkdir(parents=True, exist_ok=False)
    results = []
    for campaign_id, campaign_title in CAMPAIGNS.items():
        if campaign_id == "WMC-03":
            trial = (causal_trials or {}).get(campaign_id)
            if trial is None:
                results.append(_blocked_campaign(
                    campaign_id, campaign_title, "PREREGISTERED_RANDOMIZED_TRIAL_NOT_SUPPLIED"
                ))
                continue
            if not isinstance(trial, Mapping) or not {"protocol", "records"}.issubset(trial):
                raise CampaignOrchestrationError(
                    "WMC-03 trial must contain protocol and records"
                )
            causal_result = evaluate_wmc03(trial["protocol"], trial["records"])
            campaign_root = root / campaign_id
            campaign_root.mkdir()
            (campaign_root / "results.json").write_text(
                json.dumps(causal_result, indent=2, sort_keys=True, allow_nan=False) + "\\n",
                encoding="utf-8",
            )
            results.append(causal_result)
            continue
        if campaign_id not in EXECUTABLE_CAMPAIGNS:
            results.append(_blocked_campaign(
                campaign_id,
                campaign_title,
                "CAMPAIGN_SPECIFIC_PROTOCOL_AND_EXECUTOR_NOT_IMPLEMENTED",
            ))
            continue
        if campaign_id not in datasets:
            results.append(_blocked_campaign(
                campaign_id, campaign_title, "CAMPAIGN_DATASET_NOT_SUPPLIED"
            ))
            continue

        normalized, dataset_sha256 = _validate_dataset(campaign_id, datasets[campaign_id], config)
        protocol = {
            "schema": SCHEMA,
            "campaign_id": campaign_id,
            "config": {
                "observation_dim": config.observation_dim,
                "action_dim": config.action_dim,
                "latent_dim": config.latent_dim,
                "hidden_dim": config.hidden_dim,
                "ema_decay": config.ema_decay,
                "learning_rate": config.learning_rate,
            },
            "seeds": list(seeds),
            "training_steps": training_steps,
            "train_validation_test_policy": "disjoint caller-provided split identifiers",
        }
        protocol_sha256 = _canonical_digest(protocol)
        campaign_root = root / campaign_id
        campaign_root.mkdir()
        per_seed = []
        for seed in seeds:
            model = JEPAInspiredWorldModel(config, seed=seed, device=device)
            train = normalized["train"]
            for _ in range(training_steps):
                model.train_step(
                    train["observations"], train["actions"], train["next_observations"]
                )
            validation = normalized["validation"]
            validation_metrics = model.evaluate(
                validation["observations"], validation["actions"],
                validation["next_observations"],
            )
            test = normalized["test"]
            test_metrics = model.evaluate(
                test["observations"], test["actions"], test["next_observations"]
            )
            ablation = model.action_ablation(
                test["observations"], test["actions"], test["next_observations"]
            )
            seed_root = campaign_root / f"seed-{seed}"
            seed_root.mkdir()
            checkpoint = model.save_checkpoint(seed_root / "model.pt")
            per_seed.append({
                "seed": seed,
                "training_steps": model.training_steps,
                "validation_metrics": validation_metrics,
                "held_out_test_metrics": test_metrics,
                "action_ablation": ablation,
                "model_artifact": checkpoint,
                "assurance_model_run": model.assurance_record(test_metrics),
            })

        test_mse = [item["held_out_test_metrics"]["latent_mse"] for item in per_seed]
        test_cosine = [
            item["held_out_test_metrics"]["mean_cosine_similarity"] for item in per_seed
        ]
        action_improvement = [
            item["action_ablation"]["latent_mse_improvement"] for item in per_seed
        ]
        campaign_result = {
            "campaign_id": campaign_id,
            "title": campaign_title,
            "execution_status": "COMPLETED_PREDICTIVE_EXPERIMENT",
            "acceptance_status": "NOT_SCIENTIFICALLY_VALIDATED",
            "protocol": protocol,
            "protocol_sha256": protocol_sha256,
            "dataset_sha256": dataset_sha256,
            "split_counts": {
                split: len(normalized[split]["split_ids"])
                for split in ("train", "validation", "test")
            },
            "seeds": per_seed,
            "summary": {
                "held_out_latent_mse": _mean_std(test_mse),
                "held_out_mean_cosine_similarity": _mean_std(test_cosine),
                "action_ablation_mse_improvement": _mean_std(action_improvement),
            },
            "researchos_submission_status": "NOT_SUBMITTED",
            "blockers": [
                "INDEPENDENT_REPRODUCTION_NOT_PERFORMED",
                "PHYSICAL_OR_DOMAIN_VALIDATION_NOT_PERFORMED",
                "CAUSAL_IDENTIFICATION_NOT_ESTABLISHED",
                "MODEL_AND_DATASET_HASHES_ARE_INTEGRITY_FINGERPRINTS_NOT_AUTHENTICATED_PROVENANCE",
            ],
            "solution_or_scientific_claim": False,
        }
        (campaign_root / "results.json").write_text(
            json.dumps(campaign_result, indent=2, sort_keys=True, allow_nan=False) + "\n",
            encoding="utf-8",
        )
        results.append(campaign_result)

    report = {
        "schema": SCHEMA,
        "campaigns": results,
        "counts": {
            "total_campaigns": len(CAMPAIGNS),
            "completed_predictive_experiments": sum(
                item["execution_status"] == "COMPLETED_PREDICTIVE_EXPERIMENT"
                for item in results
            ),
            "blocked_campaigns": sum(item["execution_status"] == "BLOCKED" for item in results),
            "scientifically_validated_campaigns": 0,
        },
        "overall_acceptance_status": "NOT_SCIENTIFICALLY_VALIDATED",
        "solution_or_scientific_claim": False,
        "limitations": [
            "Only WMC-01 and WMC-02 have an executable predictive baseline in this increment.",
            "WMC-03 requires intervention design and causal identification.",
            "WMC-04 requires a separately evaluated long-horizon planner.",
            "WMC-05 requires sequential-task adaptation and forgetting measurements.",
            "WMC-06 requires an auditable discovery loop and independent reproduction.",
            "Disjoint split identifiers reduce accidental leakage but do not authenticate datasets.",
            "Latent prediction and action ablation do not establish physical understanding or causality.",
        ],
    }
    report["run_digest"] = _canonical_digest(report)
    (root / "results.json").write_text(
        json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    manifest = {
        str(path.relative_to(root)): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted(root.rglob("*")) if path.is_file()
    }
    (root / "manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return report
