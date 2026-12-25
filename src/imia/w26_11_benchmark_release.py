"""Frozen benchmark release manifests with artifact-integrity verification.

This layer binds benchmark inputs to exact bytes. It does not authenticate the
source of those bytes, verify signatures in a source register, inspect dataset
semantics, or prove independence, split disjointness, or scientific validity.
"""
from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import Any

SCHEMA = "imia.benchmark-release-manifest.v1"
REQUIRED_ROLES = frozenset({
    "train_data",
    "validation_data",
    "test_data",
    "split_manifest",
    "source_register",
    "preregistered_protocol",
    "candidate",
    "baseline_bundle",
    "analysis_plan",
    "environment_lock",
})


class BenchmarkReleaseError(ValueError):
    """Raised when a frozen benchmark release is incomplete or inconsistent."""


def _canonical_bytes(value: Any) -> bytes:
    try:
        return json.dumps(
            value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
            allow_nan=False,
        ).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise BenchmarkReleaseError(f"value is not canonical JSON: {exc}") from exc


def _sha256(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _required_text(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise BenchmarkReleaseError(f"{field} must be a non-empty string")
    return value


def _validate_timestamp(value: Any) -> None:
    _required_text(value, "created_utc")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (AttributeError, TypeError, ValueError) as exc:
        raise BenchmarkReleaseError("created_utc must be an ISO-8601 timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise BenchmarkReleaseError("created_utc must include a timezone")


def build_benchmark_release_manifest(
    *,
    release_id: str,
    version: str,
    created_utc: str,
    artifacts: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """Bind required benchmark artifacts to their exact byte-level SHA-256 digests.

    Each artifact mapping requires artifact_id, role, version, source_reference,
    license_id, and content (bytes). Artifact bytes are hashed but never copied
    into the returned manifest.
    """
    _required_text(release_id, "release_id")
    _required_text(version, "version")
    _validate_timestamp(created_utc)
    if not isinstance(artifacts, Sequence) or isinstance(artifacts, (str, bytes)) or not artifacts:
        raise BenchmarkReleaseError("artifacts must be a non-empty sequence")

    records: list[dict[str, str]] = []
    seen_ids: set[str] = set()
    seen_roles: set[str] = set()
    for index, artifact in enumerate(artifacts):
        if not isinstance(artifact, Mapping):
            raise BenchmarkReleaseError(f"artifacts[{index}] must be a mapping")
        artifact_id = _required_text(artifact.get("artifact_id"), f"artifacts[{index}].artifact_id")
        role = _required_text(artifact.get("role"), f"artifacts[{index}].role")
        artifact_version = _required_text(artifact.get("version"), f"artifacts[{index}].version")
        source_reference = _required_text(
            artifact.get("source_reference"), f"artifacts[{index}].source_reference"
        )
        license_id = _required_text(artifact.get("license_id"), f"artifacts[{index}].license_id")
        content = artifact.get("content")
        if not isinstance(content, bytes) or not content:
            raise BenchmarkReleaseError(f"artifacts[{index}].content must be non-empty bytes")
        if artifact_id in seen_ids:
            raise BenchmarkReleaseError(f"duplicate artifact_id: {artifact_id!r}")
        if role in seen_roles:
            raise BenchmarkReleaseError(f"duplicate artifact role: {role!r}")
        seen_ids.add(artifact_id)
        seen_roles.add(role)
        records.append({
            "artifact_id": artifact_id,
            "role": role,
            "version": artifact_version,
            "source_reference": source_reference,
            "license_id": license_id,
            "sha256": _sha256(content),
            "byte_count": len(content),
        })

    missing = REQUIRED_ROLES - seen_roles
    unexpected = seen_roles - REQUIRED_ROLES
    if missing or unexpected:
        raise BenchmarkReleaseError(
            f"artifact role mismatch; missing={sorted(missing)}, unexpected={sorted(unexpected)}"
        )
    records.sort(key=lambda item: item["artifact_id"])
    manifest: dict[str, Any] = {
        "schema": SCHEMA,
        "release_id": release_id,
        "version": version,
        "created_utc": created_utc,
        "artifacts": records,
        "required_roles": sorted(REQUIRED_ROLES),
        "independence_verified": False,
        "source_authenticity_verified": False,
        "split_disjointness_verified": False,
        "scientific_validity_established": False,
    }
    manifest["manifest_sha256"] = _sha256(_canonical_bytes(manifest))
    return manifest


def verify_benchmark_release_manifest(
    manifest: Mapping[str, Any],
    artifact_bytes: Mapping[str, bytes],
) -> dict[str, Any]:
    """Verify manifest digest and supplied artifact bytes; report missing/extra inputs."""
    errors: list[str] = []
    if not isinstance(manifest, Mapping):
        return {"valid": False, "errors": ["manifest must be a mapping"]}
    payload = dict(manifest)
    claimed_digest = payload.pop("manifest_sha256", None)
    try:
        actual_digest = _sha256(_canonical_bytes(payload))
        if claimed_digest != actual_digest:
            errors.append("manifest digest mismatch")
    except BenchmarkReleaseError as exc:
        errors.append(str(exc))
        actual_digest = None

    if manifest.get("schema") != SCHEMA:
        errors.append("unsupported benchmark release schema")
    if not isinstance(artifact_bytes, Mapping):
        errors.append("artifact_bytes must map artifact IDs to bytes")
        artifact_bytes = {}
    records = manifest.get("artifacts")
    if not isinstance(records, list):
        errors.append("manifest artifacts must be a list")
        records = []

    expected_ids: set[str] = set()
    for index, record in enumerate(records):
        if not isinstance(record, Mapping):
            errors.append(f"artifact record {index} must be a mapping")
            continue
        artifact_id = record.get("artifact_id")
        if not isinstance(artifact_id, str) or not artifact_id:
            errors.append(f"artifact record {index} has an invalid artifact_id")
            continue
        if artifact_id in expected_ids:
            errors.append(f"duplicate manifest artifact_id: {artifact_id!r}")
            continue
        expected_ids.add(artifact_id)
        raw = artifact_bytes.get(artifact_id)
        if not isinstance(raw, bytes):
            errors.append(f"missing artifact bytes for {artifact_id!r}")
            continue
        if _sha256(raw) != record.get("sha256"):
            errors.append(f"artifact digest mismatch for {artifact_id!r}")
        if len(raw) != record.get("byte_count"):
            errors.append(f"artifact byte count mismatch for {artifact_id!r}")

    supplied_ids = set(artifact_bytes)
    if any(not isinstance(item, str) for item in supplied_ids):
        errors.append("artifact_bytes keys must be strings")
    for extra in sorted(item for item in supplied_ids - expected_ids if isinstance(item, str)):
        errors.append(f"unexpected artifact bytes supplied for {extra!r}")
    roles = {
        record.get("role") for record in records if isinstance(record, Mapping)
    }
    if roles != REQUIRED_ROLES:
        errors.append("manifest artifact roles do not match the required role set")

    return {
        "valid": not errors,
        "errors": errors,
        "manifest_sha256": actual_digest,
        "artifact_count": len(expected_ids),
        "artifact_bytes_verified": not any(
            "artifact" in error and ("digest mismatch" in error or "missing" in error)
            for error in errors
        ),
        "independence_verified": False,
        "source_authenticity_verified": False,
        "split_disjointness_verified": False,
        "scientific_validity_established": False,
    }
