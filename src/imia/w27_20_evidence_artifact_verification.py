"""W27.20 byte-level verification for signed operational evidence references.

Artifacts are supplied by the caller as an explicit reference-to-bytes mapping.
This module performs no network access, path traversal, or implicit retrieval.
"""
from __future__ import annotations

import hashlib
from collections.abc import Mapping, Sequence
from typing import Any

from imia.w27_19_operational_independence_evidence import (
    assess_witness_independence_evidence,
)

ARTIFACT_VERIFICATION_SCHEMA = "imia.w27-20-evidence-artifact-verification.v1"


def verify_witness_evidence_artifacts(
    *,
    witnesses: Sequence[Mapping[str, Any]],
    evidence_artifacts: Mapping[str, bytes],
    required_dimensions: Sequence[str] | None = None,
    minimum_distinct_operational_domains: int = 2,
) -> dict[str, Any]:
    """Verify that caller-supplied artifact bytes match signed SHA-256 references.

    A reference is considered content-verified only when its attestation signature
    was accepted by W27.19 and the supplied bytes hash to the signed digest.
    The caller is responsible for acquiring artifacts through a trusted process.
    """
    if not isinstance(evidence_artifacts, Mapping):
        return _invalid("evidence_artifacts must map references to bytes")
    for reference, content in evidence_artifacts.items():
        if not isinstance(reference, str) or not reference.strip():
            return _invalid("artifact references must be non-empty strings")
        if not isinstance(content, bytes):
            return _invalid(f"artifact content for {reference!r} must be bytes")

    assessment_args: dict[str, Any] = {
        "witnesses": witnesses,
        "minimum_distinct_operational_domains": minimum_distinct_operational_domains,
    }
    if required_dimensions is not None:
        assessment_args["required_dimensions"] = required_dimensions
    signed = assess_witness_independence_evidence(**assessment_args)

    witness_results: list[dict[str, Any]] = []
    missing: list[dict[str, str]] = []
    mismatched: list[dict[str, str]] = []
    verified_count = 0
    for profile in signed.get("witness_profiles", []):
        artifact_checks: list[dict[str, str]] = []
        for attestation in profile.get("verified_attestations", []):
            reference = attestation["evidence_ref"]
            expected = attestation["evidence_sha256"]
            content = evidence_artifacts.get(reference)
            if content is None:
                missing.append({"witness_id": profile["witness_id"], "evidence_ref": reference})
                artifact_checks.append({
                    "dimension": attestation["dimension"],
                    "evidence_ref": reference,
                    "status": "MISSING",
                })
                continue
            actual = hashlib.sha256(content).hexdigest()
            if actual != expected:
                mismatched.append({
                    "witness_id": profile["witness_id"],
                    "evidence_ref": reference,
                    "expected_sha256": expected,
                    "actual_sha256": actual,
                })
                artifact_checks.append({
                    "dimension": attestation["dimension"],
                    "evidence_ref": reference,
                    "status": "DIGEST_MISMATCH",
                })
                continue
            verified_count += 1
            artifact_checks.append({
                "dimension": attestation["dimension"],
                "evidence_ref": reference,
                "status": "CONTENT_VERIFIED",
            })
        witness_results.append({
            "witness_id": profile["witness_id"],
            "artifact_checks": artifact_checks,
            "content_verified_attestation_count": sum(
                item["status"] == "CONTENT_VERIFIED" for item in artifact_checks
            ),
        })

    valid = bool(signed.get("valid")) and not missing and not mismatched
    return {
        "schema": ARTIFACT_VERIFICATION_SCHEMA,
        "valid": valid,
        "signed_evidence_assessment_valid": bool(signed.get("valid")),
        "content_verified": valid,
        "errors": [] if valid else [
            *signed.get("errors", []),
            *(["one or more signed artifact references were not supplied"] if missing else []),
            *(["one or more supplied artifacts failed their signed SHA-256 digest"] if mismatched else []),
        ],
        "verified_artifact_count": verified_count,
        "missing_artifacts": missing,
        "digest_mismatches": mismatched,
        "witness_results": witness_results,
        "artifact_bytes_verified": True,
        "artifact_source_authenticity_established": False,
        "reviewer_identity_authenticated": False,
        "operational_domain_independence_established": False,
        "trusted_time_established": False,
        "scientific_truth_established": False,
    }


def _invalid(error: str) -> dict[str, Any]:
    return {
        "schema": ARTIFACT_VERIFICATION_SCHEMA,
        "valid": False,
        "signed_evidence_assessment_valid": False,
        "content_verified": False,
        "errors": [error],
        "verified_artifact_count": 0,
        "missing_artifacts": [],
        "digest_mismatches": [],
        "witness_results": [],
        "artifact_bytes_verified": False,
        "artifact_source_authenticity_established": False,
        "reviewer_identity_authenticated": False,
        "operational_domain_independence_established": False,
        "trusted_time_established": False,
        "scientific_truth_established": False,
    }
