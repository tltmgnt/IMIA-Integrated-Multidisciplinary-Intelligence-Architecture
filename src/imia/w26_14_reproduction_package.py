"""Content-verifiable evaluation reports and reproducibility package manifests.

This module verifies report bytes/digests against a frozen benchmark release
and records the declared environment/command needed for a separate rerun.
It does not launch subprocesses, provision environments, or authenticate runs.
"""
from __future__ import annotations

import hashlib
import json
import platform
import sys
from collections.abc import Mapping, Sequence
from typing import Any

from imia.w26_11_benchmark_release import verify_benchmark_release_manifest
from imia.w26_12_release_evaluation import SCHEMA as EVALUATION_SCHEMA
from imia.w26_13_independent_benchmark_review import (
    BenchmarkReviewError,
    create_reproduction_receipt,
)

PACKAGE_SCHEMA = "imia.w26-14-reproduction-package.v1"


class ReproductionPackageError(ValueError):
    """Raised when an evaluation report or reproduction package is invalid."""


def _canonical_bytes(value: Any) -> bytes:
    try:
        return json.dumps(value, sort_keys=True, separators=(",", ":"),
                          ensure_ascii=False, allow_nan=False).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise ReproductionPackageError(f"value is not canonical JSON: {exc}") from exc


def _digest(value: Any) -> str:
    return hashlib.sha256(_canonical_bytes(value)).hexdigest()


def verify_evaluation_report(
    *,
    report: Mapping[str, Any],
    manifest: Mapping[str, Any],
    artifact_bytes: Mapping[str, bytes],
) -> dict[str, Any]:
    """Recompute report digest and verify its exact release/artifact bindings."""
    release = verify_benchmark_release_manifest(manifest, artifact_bytes)
    if not release.get("valid"):
        raise ReproductionPackageError(
            "benchmark release verification failed: " + "; ".join(release.get("errors", []))
        )
    if not isinstance(report, Mapping):
        raise ReproductionPackageError("evaluation report must be a mapping")
    payload = dict(report)
    claimed = payload.pop("evaluation_sha256", None)
    actual = _digest(payload)
    errors: list[str] = []
    if claimed != actual:
        errors.append("evaluation report digest mismatch")
    if report.get("schema") != EVALUATION_SCHEMA:
        errors.append("unsupported evaluation report schema")
    if report.get("release_id") != manifest.get("release_id"):
        errors.append("evaluation report release_id mismatch")
    if report.get("release_version") != manifest.get("version"):
        errors.append("evaluation report release_version mismatch")
    if report.get("manifest_sha256") != release["manifest_sha256"]:
        errors.append("evaluation report manifest digest mismatch")
    if report.get("release_integrity_verified") is not True:
        errors.append("evaluation report does not declare verified release integrity")
    records = manifest.get("artifacts", [])
    expected_roles = {
        item.get("role"): item.get("sha256")
        for item in records if isinstance(item, Mapping)
    }
    if report.get("artifact_role_digests") != expected_roles:
        errors.append("evaluation report artifact-role digest map mismatch")
    for flag in (
        "preregistration_timing_verified", "source_authenticity_verified",
        "independent_curation_verified", "held_out_access_controls_verified",
        "scientific_superiority_established", "scientific_truth_established",
    ):
        if report.get(flag) is not False:
            errors.append(f"evaluation report assurance boundary {flag!r} is not explicit false")
    if not isinstance(report.get("evaluation"), Mapping):
        errors.append("evaluation report has no evaluation result mapping")
    if not isinstance(report.get("paired_uncertainty"), Mapping):
        errors.append("evaluation report has no paired uncertainty mapping")
    return {
        "valid": not errors,
        "errors": errors,
        "evaluation_sha256": actual,
        "manifest_sha256": release["manifest_sha256"],
        "artifact_role_digests": expected_roles,
    }


def create_reproduction_package(
    *,
    report: Mapping[str, Any],
    manifest: Mapping[str, Any],
    artifact_bytes: Mapping[str, bytes],
    command: Sequence[str],
    working_directory: str,
    python_version: str | None = None,
    platform_description: str | None = None,
    implementation: str | None = None,
) -> dict[str, Any]:
    """Create a digest-bound rerun manifest; this function does not execute it."""
    verified = verify_evaluation_report(
        report=report, manifest=manifest, artifact_bytes=artifact_bytes
    )
    if not verified["valid"]:
        raise ReproductionPackageError("; ".join(verified["errors"]))
    if not isinstance(command, Sequence) or isinstance(command, (str, bytes)) or not command:
        raise ReproductionPackageError("command must be a non-empty argument sequence")
    if any(not isinstance(part, str) or not part for part in command):
        raise ReproductionPackageError("every command argument must be a non-empty string")
    if not isinstance(working_directory, str) or not working_directory.strip():
        raise ReproductionPackageError("working_directory must be a non-empty string")
    records = {
        item["role"]: item for item in manifest["artifacts"]
        if isinstance(item, Mapping)
    }
    environment = records.get("environment_lock")
    if environment is None:
        raise ReproductionPackageError("release has no environment_lock artifact")
    lock_bytes = artifact_bytes[environment["artifact_id"]]
    if hashlib.sha256(lock_bytes).hexdigest() != environment["sha256"]:
        raise ReproductionPackageError("environment lock bytes do not match release")
    package: dict[str, Any] = {
        "schema": PACKAGE_SCHEMA,
        "release_id": manifest["release_id"],
        "manifest_sha256": verified["manifest_sha256"],
        "evaluation_sha256": verified["evaluation_sha256"],
        "artifact_role_digests": verified["artifact_role_digests"],
        "environment_lock_artifact_id": environment["artifact_id"],
        "environment_lock_sha256": environment["sha256"],
        "command": list(command),
        "working_directory": working_directory.strip(),
        "python_version": python_version or sys.version,
        "platform": platform_description or platform.platform(),
        "implementation": implementation or platform.python_implementation(),
        "execution_performed": False,
        "environment_provisioned": False,
        "execution_authenticated": False,
        "independent_reproduction_established": False,
        "scientific_truth_established": False,
    }
    package["package_sha256"] = _digest(package)
    return package


def verify_reproduction_package(
    *,
    package: Mapping[str, Any],
    report: Mapping[str, Any],
    manifest: Mapping[str, Any],
    artifact_bytes: Mapping[str, bytes],
) -> dict[str, Any]:
    """Verify package integrity and its exact report/release/environment bindings."""
    verified = verify_evaluation_report(
        report=report, manifest=manifest, artifact_bytes=artifact_bytes
    )
    errors = list(verified["errors"])
    if not isinstance(package, Mapping):
        return {"valid": False, "errors": ["package must be a mapping"]}
    payload = dict(package)
    claimed = payload.pop("package_sha256", None)
    try:
        actual = _digest(payload)
    except ReproductionPackageError as exc:
        return {"valid": False, "errors": [str(exc)]}
    if claimed != actual:
        errors.append("reproduction package digest mismatch")
    if package.get("schema") != PACKAGE_SCHEMA:
        errors.append("unsupported reproduction package schema")
    if package.get("manifest_sha256") != verified.get("manifest_sha256"):
        errors.append("package is bound to a different release")
    if package.get("evaluation_sha256") != verified.get("evaluation_sha256"):
        errors.append("package is bound to a different evaluation report")
    if package.get("artifact_role_digests") != verified.get("artifact_role_digests"):
        errors.append("package artifact-role digest map mismatch")
    if package.get("execution_performed") is not False:
        errors.append("package execution status must remain explicitly false")
    records = {
        item["role"]: item for item in manifest.get("artifacts", [])
        if isinstance(item, Mapping) and "role" in item
    }
    environment = records.get("environment_lock")
    if environment is None:
        errors.append("release has no environment_lock artifact")
    else:
        if package.get("environment_lock_artifact_id") != environment.get("artifact_id"):
            errors.append("package environment-lock artifact ID mismatch")
        if package.get("environment_lock_sha256") != environment.get("sha256"):
            errors.append("package environment-lock digest mismatch")
    return {
        "valid": not errors,
        "errors": errors,
        "package_sha256": actual,
        "execution_authenticated": False,
        "independent_reproduction_established": False,
    }


def create_verified_reproduction_receipt(
    *,
    package: Mapping[str, Any],
    report: Mapping[str, Any],
    manifest: Mapping[str, Any],
    artifact_bytes: Mapping[str, bytes],
    reproducer_id: str,
    reproducer_affiliation: str,
    executed_utc: str,
    outcome: str,
    reproduced_evaluation_sha256: str | None,
    discrepancy_summary: str = "",
) -> dict[str, Any]:
    """Create W26.13 receipt only after validating report and package content."""
    checked = verify_reproduction_package(
        package=package, report=report, manifest=manifest, artifact_bytes=artifact_bytes
    )
    if not checked["valid"]:
        raise ReproductionPackageError("; ".join(checked["errors"]))
    try:
        receipt = create_reproduction_receipt(
            manifest=manifest, artifact_bytes=artifact_bytes,
            evaluation_report=report, reproducer_id=reproducer_id,
            reproducer_affiliation=reproducer_affiliation, executed_utc=executed_utc,
            command=" ".join(package["command"]), outcome=outcome,
            reproduced_evaluation_sha256=reproduced_evaluation_sha256,
            discrepancy_summary=discrepancy_summary,
        )
    except BenchmarkReviewError as exc:
        raise ReproductionPackageError(str(exc)) from exc
    receipt["reproduction_package_sha256"] = checked["package_sha256"]
    receipt["receipt_sha256"] = _digest({
        key: value for key, value in receipt.items() if key != "receipt_sha256"
    })
    return receipt
