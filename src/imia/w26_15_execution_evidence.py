"""Content-addressed evidence bundles for externally executed reproductions.

The caller supplies captured process outputs and metadata. This module does not
launch commands, authenticate machines or people, or claim scientific truth.
"""
from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from datetime import datetime
from typing import Any

EXECUTION_SCHEMA = "imia.w26-15-execution-evidence.v1"


class ExecutionEvidenceError(ValueError):
    """Raised when execution evidence is incomplete or internally inconsistent."""


def _canonical_bytes(value: Any) -> bytes:
    try:
        return json.dumps(
            value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
            allow_nan=False,
        ).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise ExecutionEvidenceError(f"value is not canonical JSON: {exc}") from exc


def _digest_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _digest(value: Any) -> str:
    return _digest_bytes(_canonical_bytes(value))


def _timestamp(value: str, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ExecutionEvidenceError(f"{field} must be a non-empty ISO-8601 timestamp")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ExecutionEvidenceError(f"{field} must be an ISO-8601 timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ExecutionEvidenceError(f"{field} must include a UTC offset")
    return value


def create_execution_evidence(
    *,
    package: Mapping[str, Any],
    stdout: bytes,
    stderr: bytes,
    exit_code: int,
    started_utc: str,
    completed_utc: str,
    output_artifacts: Mapping[str, bytes],
    reproducer_id: str,
    reproducer_affiliation: str,
    machine_description: str,
    reproduced_evaluation_sha256: str | None = None,
    discrepancy_summary: str = "",
) -> dict[str, Any]:
    """Create a digest-bound record from outputs captured by an external runner.

    Raw byte payloads are deliberately supplied separately and must be retained
    by the caller. The returned record binds each payload by byte count and SHA-256.
    """
    if not isinstance(package, Mapping):
        raise ExecutionEvidenceError("package must be a mapping")
    package_digest = package.get("package_sha256")
    if not isinstance(package_digest, str) or len(package_digest) != 64:
        raise ExecutionEvidenceError("package must contain a package_sha256 digest")
    if not isinstance(stdout, bytes) or not isinstance(stderr, bytes):
        raise ExecutionEvidenceError("stdout and stderr must be bytes")
    if isinstance(exit_code, bool) or not isinstance(exit_code, int):
        raise ExecutionEvidenceError("exit_code must be an integer")
    started = _timestamp(started_utc, "started_utc")
    completed = _timestamp(completed_utc, "completed_utc")
    start_dt = datetime.fromisoformat(started.replace("Z", "+00:00"))
    end_dt = datetime.fromisoformat(completed.replace("Z", "+00:00"))
    if end_dt < start_dt:
        raise ExecutionEvidenceError("completed_utc precedes started_utc")
    for value, field in (
        (reproducer_id, "reproducer_id"),
        (reproducer_affiliation, "reproducer_affiliation"),
        (machine_description, "machine_description"),
    ):
        if not isinstance(value, str) or not value.strip():
            raise ExecutionEvidenceError(f"{field} must be a non-empty string")
    if not isinstance(output_artifacts, Mapping):
        raise ExecutionEvidenceError("output_artifacts must be a mapping")
    outputs: dict[str, dict[str, Any]] = {}
    for name, content in sorted(output_artifacts.items()):
        if not isinstance(name, str) or not name.strip():
            raise ExecutionEvidenceError("output artifact names must be non-empty strings")
        if name in outputs:
            raise ExecutionEvidenceError(f"duplicate output artifact name: {name}")
        if not isinstance(content, bytes):
            raise ExecutionEvidenceError(f"output artifact {name!r} must be bytes")
        outputs[name] = {"byte_count": len(content), "sha256": _digest_bytes(content)}

    if exit_code != 0:
        if reproduced_evaluation_sha256 is not None:
            raise ExecutionEvidenceError("failed process cannot claim a reproduced evaluation digest")
        if discrepancy_summary:
            raise ExecutionEvidenceError("failed process cannot claim an evaluation discrepancy")
        outcome = "process_failed"
    elif reproduced_evaluation_sha256 is None:
        if discrepancy_summary:
            raise ExecutionEvidenceError("discrepancy summary requires a reproduced evaluation digest")
        outcome = "completed_unassessed"
    elif reproduced_evaluation_sha256 == package.get("evaluation_sha256"):
        if discrepancy_summary:
            raise ExecutionEvidenceError("matching evaluation cannot include a discrepancy summary")
        outcome = "exact_reproduction"
    else:
        if not isinstance(discrepancy_summary, str) or not discrepancy_summary.strip():
            raise ExecutionEvidenceError("mismatched evaluation requires a discrepancy summary")
        outcome = "discrepancy"

    record: dict[str, Any] = {
        "schema": EXECUTION_SCHEMA,
        "package_sha256": package_digest,
        "release_id": package.get("release_id"),
        "manifest_sha256": package.get("manifest_sha256"),
        "evaluation_sha256": package.get("evaluation_sha256"),
        "environment_lock_sha256": package.get("environment_lock_sha256"),
        "command": package.get("command"),
        "working_directory": package.get("working_directory"),
        "started_utc": started,
        "completed_utc": completed,
        "exit_code": exit_code,
        "outcome": outcome,
        "stdout": {"byte_count": len(stdout), "sha256": _digest_bytes(stdout)},
        "stderr": {"byte_count": len(stderr), "sha256": _digest_bytes(stderr)},
        "output_artifacts": outputs,
        "reproducer_id": reproducer_id.strip(),
        "reproducer_affiliation": reproducer_affiliation.strip(),
        "machine_description": machine_description.strip(),
        "reproduced_evaluation_sha256": reproduced_evaluation_sha256,
        "discrepancy_summary": discrepancy_summary.strip(),
        "execution_authenticated": False,
        "machine_identity_authenticated": False,
        "environment_provisioning_authenticated": False,
        "reviewer_independence_established": False,
        "scientific_truth_established": False,
    }
    record["evidence_sha256"] = _digest(record)
    return record


def verify_execution_evidence(
    *,
    record: Mapping[str, Any],
    package: Mapping[str, Any],
    stdout: bytes,
    stderr: bytes,
    output_artifacts: Mapping[str, bytes],
) -> dict[str, Any]:
    """Verify the record digest, package binding and retained raw output bytes."""
    errors: list[str] = []
    if not isinstance(record, Mapping):
        return {"valid": False, "errors": ["record must be a mapping"]}
    if not isinstance(package, Mapping):
        return {"valid": False, "errors": ["package must be a mapping"]}
    payload = dict(record)
    claimed = payload.pop("evidence_sha256", None)
    try:
        actual = _digest(payload)
    except ExecutionEvidenceError as exc:
        return {"valid": False, "errors": [str(exc)]}
    if claimed != actual:
        errors.append("execution evidence digest mismatch")
    if record.get("schema") != EXECUTION_SCHEMA:
        errors.append("unsupported execution evidence schema")
    if record.get("package_sha256") != package.get("package_sha256"):
        errors.append("execution evidence is bound to a different package")
    if record.get("evaluation_sha256") != package.get("evaluation_sha256"):
        errors.append("execution evidence evaluation digest mismatch")
    if not isinstance(stdout, bytes) or record.get("stdout") != {
        "byte_count": len(stdout) if isinstance(stdout, bytes) else None,
        "sha256": _digest_bytes(stdout) if isinstance(stdout, bytes) else None,
    }:
        errors.append("stdout bytes do not match evidence record")
    if not isinstance(stderr, bytes) or record.get("stderr") != {
        "byte_count": len(stderr) if isinstance(stderr, bytes) else None,
        "sha256": _digest_bytes(stderr) if isinstance(stderr, bytes) else None,
    }:
        errors.append("stderr bytes do not match evidence record")
    if not isinstance(output_artifacts, Mapping):
        errors.append("output_artifacts must be a mapping")
    else:
        expected = record.get("output_artifacts")
        actual_outputs = {
            name: {"byte_count": len(content), "sha256": _digest_bytes(content)}
            for name, content in sorted(output_artifacts.items())
            if isinstance(name, str) and isinstance(content, bytes)
        }
        if expected != actual_outputs or len(actual_outputs) != len(output_artifacts):
            errors.append("output artifact bytes do not match evidence record")
    return {
        "valid": not errors,
        "errors": errors,
        "evidence_sha256": actual,
        "execution_authenticated": False,
        "machine_identity_authenticated": False,
        "scientific_truth_established": False,
    }
