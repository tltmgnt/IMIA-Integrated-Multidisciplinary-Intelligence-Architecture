"""Release-bound empirical evaluation over verified W26.11 benchmark artifacts.

The evaluator consumes frozen JSON artifacts only after byte-level manifest
verification. It does not authenticate sources, execute candidate code, prove
preregistration timing, or establish scientific validity.
"""
from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from typing import Any

from imia.active_learning import ExperimentCandidate
from imia.w26_11_benchmark_release import verify_benchmark_release_manifest
from imia.w26_8_evaluation import evaluate_held_out_active_learning
from imia.w26_9_uncertainty import summarize_paired_deltas

SCHEMA = "imia.release-bound-evaluation.v1"
CANDIDATE_SCHEMA = "imia.w26-12-candidate-bundle.v1"


class ReleaseEvaluationError(ValueError):
    """Raised when a frozen release cannot safely be evaluated."""


def _json_object(raw: bytes, role: str) -> dict[str, Any]:
    if not isinstance(raw, bytes) or not raw:
        raise ReleaseEvaluationError(f"{role} must contain non-empty JSON bytes")

    def unique_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for key, value in pairs:
            if key in result:
                raise ReleaseEvaluationError(f"{role} contains duplicate JSON key {key!r}")
            result[key] = value
        return result

    try:
        value = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_pairs)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ReleaseEvaluationError(f"{role} must be valid UTF-8 JSON") from exc
    if not isinstance(value, dict):
        raise ReleaseEvaluationError(f"{role} must be a JSON object")
    return value


def _digest(value: Any) -> str:
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"),
                     ensure_ascii=False, allow_nan=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def evaluate_verified_benchmark_release(
    *,
    manifest: Mapping[str, Any],
    artifact_bytes: Mapping[str, bytes],
) -> dict[str, Any]:
    """Evaluate held-out cases bound to an intact W26.11 release.

    Artifact JSON contracts:
      train_data: {"case_ids": ["..."]}
      validation_data: {"case_ids": ["..."]} (integrity-bound; not scored)
      test_data: {"held_out_cases": [...]}
      candidate: {"schema": CANDIDATE_SCHEMA, "candidate_id": "...",
                  "evaluation_engine": "imia.w26_8.active_learning.v1"}
      baseline_bundle: {"baselines": {"name": "experiment_id", ...}}
      preregistered_protocol: {"protocol_id": "..."}
      analysis_plan: {"cost_weight": 0, "risk_weight": 0, "max_cost": 1e9,
                      "max_risk": 1, "bootstrap_resamples": 10000,
                      "bootstrap_seed": 20261225, "confidence_level": 0.95}
    """
    verification = verify_benchmark_release_manifest(manifest, artifact_bytes)
    if not verification.get("valid"):
        raise ReleaseEvaluationError(
            "benchmark release verification failed: " + "; ".join(verification.get("errors", []))
        )
    role_to_id = {
        record["role"]: record["artifact_id"]
        for record in manifest["artifacts"]
    }
    required = {
        "train_data", "validation_data", "test_data", "candidate",
        "baseline_bundle", "analysis_plan", "preregistered_protocol",
    }
    if not required.issubset(role_to_id):
        raise ReleaseEvaluationError("verified release is missing evaluation roles")

    def read(role: str) -> dict[str, Any]:
        return _json_object(artifact_bytes[role_to_id[role]], role)

    train = read("train_data")
    validation = read("validation_data")
    test = read("test_data")
    candidate = read("candidate")
    baseline = read("baseline_bundle")
    plan = read("analysis_plan")
    protocol = read("preregistered_protocol")

    if candidate.get("schema") != CANDIDATE_SCHEMA:
        raise ReleaseEvaluationError("unsupported candidate bundle schema")
    if candidate.get("evaluation_engine") != "imia.w26_8.active_learning.v1":
        raise ReleaseEvaluationError("unsupported evaluation engine declaration")
    for obj, field in ((candidate, "candidate_id"), (protocol, "protocol_id")):
        if not isinstance(obj.get(field), str) or not obj[field].strip():
            raise ReleaseEvaluationError(f"{field} must be a non-empty string")
    train_ids = train.get("case_ids")
    validation_ids = validation.get("case_ids")
    cases = test.get("held_out_cases")
    baselines = baseline.get("baselines")
    if not isinstance(train_ids, list) or any(not isinstance(x, str) or not x.strip() for x in train_ids):
        raise ReleaseEvaluationError("train_data.case_ids must be a list of non-empty strings")
    if not isinstance(validation_ids, list) or any(not isinstance(x, str) or not x.strip() for x in validation_ids):
        raise ReleaseEvaluationError("validation_data.case_ids must be a list of non-empty strings")
    if set(train_ids) & set(validation_ids):
        raise ReleaseEvaluationError("training and validation case IDs overlap")
    if not isinstance(cases, list) or not cases:
        raise ReleaseEvaluationError("test_data.held_out_cases must be a non-empty list")
    if not isinstance(baselines, dict) or not baselines:
        raise ReleaseEvaluationError("baseline_bundle.baselines must be a non-empty mapping")

    # JSON candidate descriptions become typed, immutable evaluation candidates.
    normalized_cases = []
    for index, case in enumerate(cases):
        if not isinstance(case, dict):
            raise ReleaseEvaluationError(f"held_out_cases[{index}] must be an object")
        raw_candidates = case.get("candidates")
        if not isinstance(raw_candidates, list) or not raw_candidates:
            raise ReleaseEvaluationError(f"held_out_cases[{index}].candidates must be non-empty")
        typed = []
        for item in raw_candidates:
            if not isinstance(item, dict):
                raise ReleaseEvaluationError("candidate entries must be objects")
            typed.append(ExperimentCandidate(
                experiment_id=item.get("experiment_id"),
                likelihoods=item.get("likelihoods"),
                cost=item.get("cost", 0.0),
                risk=item.get("risk", 0.0),
                feasible=item.get("feasible", True),
            ))
        normalized_cases.append({
            **case,
            "candidates": typed,
        })

    allowed_plan = {
        "cost_weight", "risk_weight", "max_cost", "max_risk",
        "bootstrap_resamples", "bootstrap_seed", "confidence_level",
    }
    if set(plan) - allowed_plan:
        raise ReleaseEvaluationError(f"analysis plan has unsupported fields: {sorted(set(plan)-allowed_plan)}")
    evaluation = evaluate_held_out_active_learning(
        training_case_ids=train_ids,
        held_out_cases=normalized_cases,
        baselines=baselines,
        cost_weight=plan.get("cost_weight", 0.0),
        risk_weight=plan.get("risk_weight", 0.0),
        max_cost=plan.get("max_cost", float("inf")),
        max_risk=plan.get("max_risk", 1.0),
    )
    paired_uncertainty = {}
    for baseline_name in baselines:
        deltas = [
            row["methods"]["active_learning"]["realized_information_gain_bits"]
            - row["methods"][baseline_name]["realized_information_gain_bits"]
            for row in evaluation["cases"]
        ]
        if len(deltas) >= 2:
            paired_uncertainty[baseline_name] = summarize_paired_deltas(
                deltas,
                confidence_level=plan.get("confidence_level", 0.95),
                resamples=plan.get("bootstrap_resamples", 10_000),
                seed=plan.get("bootstrap_seed", 20261225),
            )
        else:
            paired_uncertainty[baseline_name] = {
                "available": False,
                "reason": "at least two held-out cases are required",
                "case_count": len(deltas),
            }

    result = {
        "schema": SCHEMA,
        "release_id": manifest["release_id"],
        "release_version": manifest["version"],
        "manifest_sha256": verification["manifest_sha256"],
        "candidate_id": candidate["candidate_id"],
        "protocol_id": protocol["protocol_id"],
        "artifact_role_digests": {
            record["role"]: record["sha256"] for record in manifest["artifacts"]
        },
        "evaluation": evaluation,
        "paired_uncertainty": paired_uncertainty,
        "release_integrity_verified": True,
        "preregistration_timing_verified": False,
        "source_authenticity_verified": False,
        "independent_curation_verified": False,
        "held_out_access_controls_verified": False,
        "scientific_superiority_established": False,
        "scientific_truth_established": False,
    }
    result["evaluation_sha256"] = _digest(result)
    return result
