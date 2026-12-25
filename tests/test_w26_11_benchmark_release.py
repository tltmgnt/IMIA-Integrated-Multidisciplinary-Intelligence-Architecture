"""Tests for frozen benchmark release artifact provenance."""
import copy

import pytest

from imia.w26_11_benchmark_release import (
    REQUIRED_ROLES,
    BenchmarkReleaseError,
    build_benchmark_release_manifest,
    verify_benchmark_release_manifest,
)


def _artifacts():
    return [
        {
            "artifact_id": f"artifact-{role}",
            "role": role,
            "version": "v1",
            "source_reference": f"source:{role}",
            "license_id": "CC-BY-4.0" if role.endswith("_data") else "internal",
            "content": f"frozen bytes for {role}".encode(),
        }
        for role in sorted(REQUIRED_ROLES)
    ]


def _manifest():
    artifacts = _artifacts()
    manifest = build_benchmark_release_manifest(
        release_id="benchmark-release-001",
        version="1.0.0",
        created_utc="2026-12-25T12:00:00Z",
        artifacts=artifacts,
    )
    return manifest, {item["artifact_id"]: item["content"] for item in artifacts}


def test_build_and_verify_frozen_release_manifest():
    manifest, contents = _manifest()
    report = verify_benchmark_release_manifest(manifest, contents)
    assert report["valid"] is True
    assert report["artifact_count"] == len(REQUIRED_ROLES)
    assert report["artifact_bytes_verified"] is True
    assert report["independence_verified"] is False
    assert report["scientific_validity_established"] is False


def test_rejects_missing_or_unexpected_roles():
    artifacts = _artifacts()[:-1]
    with pytest.raises(BenchmarkReleaseError, match="role mismatch"):
        build_benchmark_release_manifest(
            release_id="release", version="1", created_utc="2026-12-25T12:00:00Z",
            artifacts=artifacts,
        )
    artifacts = _artifacts()
    artifacts[0]["role"] = "invented_role"
    with pytest.raises(BenchmarkReleaseError, match="role mismatch"):
        build_benchmark_release_manifest(
            release_id="release", version="1", created_utc="2026-12-25T12:00:00Z",
            artifacts=artifacts,
        )


def test_rejects_duplicate_ids_and_roles():
    artifacts = _artifacts()
    artifacts[1]["artifact_id"] = artifacts[0]["artifact_id"]
    with pytest.raises(BenchmarkReleaseError, match="duplicate artifact_id"):
        build_benchmark_release_manifest(
            release_id="release", version="1", created_utc="2026-12-25T12:00:00Z",
            artifacts=artifacts,
        )
    artifacts = _artifacts()
    artifacts[1]["role"] = artifacts[0]["role"]
    with pytest.raises(BenchmarkReleaseError, match="duplicate artifact role"):
        build_benchmark_release_manifest(
            release_id="release", version="1", created_utc="2026-12-25T12:00:00Z",
            artifacts=artifacts,
        )


def test_rejects_naive_timestamp_and_non_byte_content():
    artifacts = _artifacts()
    artifacts[0]["content"] = "not bytes"
    with pytest.raises(BenchmarkReleaseError, match="non-empty bytes"):
        build_benchmark_release_manifest(
            release_id="release", version="1", created_utc="2026-12-25T12:00:00Z",
            artifacts=artifacts,
        )
    artifacts = _artifacts()
    with pytest.raises(BenchmarkReleaseError, match="timezone"):
        build_benchmark_release_manifest(
            release_id="release", version="1", created_utc="2026-12-25T12:00:00",
            artifacts=artifacts,
        )


def test_detects_artifact_tampering_missing_and_extra_bytes():
    manifest, contents = _manifest()
    changed = dict(contents)
    changed["artifact-train_data"] += b"tampered"
    report = verify_benchmark_release_manifest(manifest, changed)
    assert report["valid"] is False
    assert any("digest mismatch" in error for error in report["errors"])

    missing = dict(contents)
    missing.pop("artifact-test_data")
    report = verify_benchmark_release_manifest(manifest, missing)
    assert report["valid"] is False
    assert any("missing artifact bytes" in error for error in report["errors"])

    extra = dict(contents)
    extra["unlisted"] = b"extra"
    report = verify_benchmark_release_manifest(manifest, extra)
    assert report["valid"] is False
    assert any("unexpected artifact bytes" in error for error in report["errors"])


def test_detects_manifest_tampering():
    manifest, contents = _manifest()
    tampered = copy.deepcopy(manifest)
    tampered["artifacts"][0]["source_reference"] = "changed"
    report = verify_benchmark_release_manifest(tampered, contents)
    assert report["valid"] is False
    assert "manifest digest mismatch" in report["errors"]


def test_rejects_empty_release_metadata():
    artifacts = _artifacts()
    with pytest.raises(BenchmarkReleaseError, match="release_id"):
        build_benchmark_release_manifest(
            release_id=" ", version="1", created_utc="2026-12-25T12:00:00Z",
            artifacts=artifacts,
        )
