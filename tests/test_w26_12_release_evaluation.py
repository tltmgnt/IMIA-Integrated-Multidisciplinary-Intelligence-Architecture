import json

import pytest

from imia.w26_11_benchmark_release import REQUIRED_ROLES, build_benchmark_release_manifest
from imia.w26_12_release_evaluation import (
    CANDIDATE_SCHEMA,
    ReleaseEvaluationError,
    evaluate_verified_benchmark_release,
)


def _release():
    cases = [
        {
            "case_id": f"test-{i}",
            "stratum": "domain-a" if i % 2 == 0 else "domain-b",
            "priors": {"A": 0.5, "B": 0.5},
            "candidates": [
                {"experiment_id": "informative", "likelihoods": {
                    "A": {"yes": 0.9, "no": 0.1}, "B": {"yes": 0.1, "no": 0.9}}},
                {"experiment_id": "weak", "likelihoods": {
                    "A": {"yes": 0.6, "no": 0.4}, "B": {"yes": 0.4, "no": 0.6}}},
            ],
            "observed_outcomes": {"informative": "yes" if i % 2 == 0 else "no", "weak": "yes"},
        }
        for i in range(4)
    ]
    payloads = {
        "train_data": {"case_ids": ["train-1", "train-2"]},
        "validation_data": {"case_ids": ["validation-1"]},
        "test_data": {"held_out_cases": cases},
        "candidate": {"schema": CANDIDATE_SCHEMA, "candidate_id": "candidate-v1",
                      "evaluation_engine": "imia.w26_8.active_learning.v1"},
        "baseline_bundle": {"baselines": {"weak_baseline": "weak"}},
        "analysis_plan": {"bootstrap_resamples": 200, "bootstrap_seed": 9},
        "preregistered_protocol": {"protocol_id": "protocol-v1"},
        "split_manifest": {"format": "test-fixture"},
        "source_register": {"format": "test-fixture"},
        "environment_lock": {"python": "3.x"},
    }
    artifacts = [
        {"artifact_id": f"id-{role}", "role": role, "version": "1",
         "source_reference": f"fixture:{role}", "license_id": "test-only",
         "content": json.dumps(payloads[role], sort_keys=True).encode()}
        for role in sorted(REQUIRED_ROLES)
    ]
    manifest = build_benchmark_release_manifest(
        release_id="release-001", version="1.0.0",
        created_utc="2026-12-25T12:00:00Z", artifacts=artifacts,
    )
    contents = {item["artifact_id"]: item["content"] for item in artifacts}
    return manifest, contents


def test_evaluates_only_after_verified_release_and_binds_result():
    manifest, contents = _release()
    result = evaluate_verified_benchmark_release(manifest=manifest, artifact_bytes=contents)
    assert result["release_integrity_verified"] is True
    assert result["release_id"] == "release-001"
    assert result["evaluation"]["held_out_case_count"] == 4
    assert result["paired_uncertainty"]["weak_baseline"]["case_count"] == 4
    assert result["scientific_superiority_established"] is False
    assert len(result["evaluation_sha256"]) == 64


def test_rejects_tampered_or_missing_release_bytes_before_evaluation():
    manifest, contents = _release()
    changed = dict(contents)
    changed["id-test_data"] += b" "
    with pytest.raises(ReleaseEvaluationError, match="verification failed"):
        evaluate_verified_benchmark_release(manifest=manifest, artifact_bytes=changed)
    missing = dict(contents)
    missing.pop("id-test_data")
    with pytest.raises(ReleaseEvaluationError, match="verification failed"):
        evaluate_verified_benchmark_release(manifest=manifest, artifact_bytes=missing)


def test_rejects_duplicate_json_keys():
    manifest, contents = _release()
    changed = dict(contents)
    changed["id-train_data"] = b'{"case_ids":[],"case_ids":["hidden"]}'
    with pytest.raises(ReleaseEvaluationError, match="verification failed"):
        evaluate_verified_benchmark_release(manifest=manifest, artifact_bytes=changed)


def test_rejects_training_validation_overlap():
    manifest, contents = _release()
    # Rebuild a fully re-hashed release whose declared split is invalid.
    contents["id-validation_data"] = b'{"case_ids":["train-1"]}'
    artifacts = []
    for record in manifest["artifacts"]:
        raw = contents[record["artifact_id"]]
        artifacts.append({
            "artifact_id": record["artifact_id"], "role": record["role"],
            "version": record["version"], "source_reference": record["source_reference"],
            "license_id": record["license_id"], "content": raw,
        })
    rebuilt = build_benchmark_release_manifest(
        release_id="release-002", version="1.0.0",
        created_utc="2026-12-25T12:00:00Z", artifacts=artifacts,
    )
    with pytest.raises(ReleaseEvaluationError, match="training and validation"):
        evaluate_verified_benchmark_release(manifest=rebuilt, artifact_bytes=contents)


def test_single_held_out_case_reports_uncertainty_unavailable():
    manifest, contents = _release()
    payload = json.loads(contents["id-test_data"])
    payload["held_out_cases"] = payload["held_out_cases"][:1]
    contents["id-test_data"] = json.dumps(payload, sort_keys=True).encode()
    artifacts = []
    for record in manifest["artifacts"]:
        artifacts.append({
            "artifact_id": record["artifact_id"], "role": record["role"],
            "version": record["version"], "source_reference": record["source_reference"],
            "license_id": record["license_id"], "content": contents[record["artifact_id"]],
        })
    rebuilt = build_benchmark_release_manifest(
        release_id="release-003", version="1.0.0",
        created_utc="2026-12-25T12:00:00Z", artifacts=artifacts,
    )
    result = evaluate_verified_benchmark_release(manifest=rebuilt, artifact_bytes=contents)
    assert result["paired_uncertainty"]["weak_baseline"]["available"] is False
