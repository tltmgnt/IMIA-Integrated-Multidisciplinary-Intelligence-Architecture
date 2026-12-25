"""Validate externally produced Lean/Coq proof-build attestations.

This module validates declared metadata; it does not execute or authenticate a
proof assistant, CI workflow, reviewer, or signature.
"""
from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Mapping
from typing import Any

_SCHEMA = "imia.formal-proof-attestation.v1"
_ASSISTANTS = {"lean", "coq"}
_HEX = re.compile(r"^[0-9a-f]{64}$")
_PASS = "passed"


def _required_text(record: Mapping[str, Any], key: str) -> str:
    value = record.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{key} must be a non-empty string")
    return value


def _digest(record: Mapping[str, Any], key: str) -> str:
    value = _required_text(record, key)
    if not _HEX.fullmatch(value):
        raise ValueError(f"{key} must be a lowercase SHA-256 digest")
    return value


def _canonical_digest(value: Mapping[str, Any]) -> str:
    encoded = json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def validate_formal_proof_attestation(
    attestation: Mapping[str, Any],
    *,
    expected_commit: str,
    expected_statement_sha256: str,
) -> dict[str, Any]:
    """Check proof-build metadata against an exact commit and theorem statement.

    A VALIDATED result means only that the supplied attestation is internally
    consistent and declares successful build/kernel checks. Authenticity and
    actual kernel execution must be established by a trusted external process.
    """
    if not isinstance(attestation, Mapping):
        raise TypeError("attestation must be a mapping")
    if not isinstance(expected_commit, str) or not expected_commit.strip():
        raise ValueError("expected_commit must be a non-empty string")
    if not _HEX.fullmatch(expected_statement_sha256):
        raise ValueError("expected_statement_sha256 must be a SHA-256 digest")

    item = dict(attestation)
    if item.get("schema") != _SCHEMA:
        raise ValueError(f"schema must equal {_SCHEMA}")
    assistant = _required_text(item, "assistant").lower()
    if assistant not in _ASSISTANTS:
        raise ValueError("assistant must be lean or coq")

    theorem = _required_text(item, "theorem")
    toolchain = _required_text(item, "toolchain_version")
    _required_text(item, "build_command")
    workflow = _required_text(item, "workflow")
    run_id = _required_text(item, "run_id")
    artifact_digest = _digest(item, "proof_artifact_sha256")
    dependency_digest = _digest(item, "dependency_lock_sha256")
    statement_digest = _digest(item, "statement_sha256")
    source_commit = _required_text(item, "source_commit")

    assumptions = item.get("assumptions")
    if not isinstance(assumptions, list) or any(
        not isinstance(value, str) or not value.strip() for value in assumptions
    ):
        raise ValueError("assumptions must be a list of non-empty strings")

    checks = item.get("checks")
    if not isinstance(checks, Mapping):
        raise TypeError("checks must be a mapping")
    build_status = checks.get("build")
    kernel_status = checks.get("kernel")
    if build_status not in {"passed", "failed", "not_run"}:
        raise ValueError("checks.build must be passed, failed, or not_run")
    if kernel_status not in {"passed", "failed", "not_run"}:
        raise ValueError("checks.kernel must be passed, failed, or not_run")

    blockers = []
    if source_commit != expected_commit:
        blockers.append("SOURCE_COMMIT_MISMATCH")
    if statement_digest != expected_statement_sha256:
        blockers.append("THEOREM_STATEMENT_MISMATCH")
    if build_status != _PASS:
        blockers.append("PROOF_BUILD_NOT_PASSED")
    if kernel_status != _PASS:
        blockers.append("KERNEL_CHECK_NOT_PASSED")

    normalized = {
        "schema": _SCHEMA,
        "assistant": assistant,
        "theorem": theorem,
        "toolchain_version": toolchain,
        "build_command": item["build_command"],
        "workflow": workflow,
        "run_id": run_id,
        "source_commit": source_commit,
        "statement_sha256": statement_digest,
        "proof_artifact_sha256": artifact_digest,
        "dependency_lock_sha256": dependency_digest,
        "assumptions": list(assumptions),
        "checks": {"build": build_status, "kernel": kernel_status},
    }
    result = {
        "schema": "imia.formal-proof-validation.v1",
        "status": "FORMAL_ARTIFACT_VALIDATED" if not blockers else "BLOCKED",
        "assistant": assistant,
        "theorem": theorem,
        "source_commit": source_commit,
        "statement_sha256": statement_digest,
        "proof_artifact_sha256": artifact_digest,
        "dependency_lock_sha256": dependency_digest,
        "assumptions": list(assumptions),
        "blockers": blockers,
        "attestation": normalized,
        "limits": {
            "attestation_authenticity_verified": False,
            "proof_assistant_execution_performed": False,
            "human_mathematical_review_performed": False,
            "global_theorem_truth_established": False,
        },
    }
    result["record_fingerprint"] = _canonical_digest(result)
    return result


def verify_formal_proof_validation_fingerprint(
    record: Mapping[str, Any],
) -> bool:
    """Detect mutation of a validation record; this is not authentication."""
    if not isinstance(record, Mapping):
        return False
    item = dict(record)
    supplied = item.pop("record_fingerprint", None)
    if not isinstance(supplied, str) or not _HEX.fullmatch(supplied):
        return False
    try:
        return supplied == _canonical_digest(item)
    except (TypeError, ValueError):
        return False
