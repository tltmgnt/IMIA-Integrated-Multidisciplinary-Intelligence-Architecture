"""W27.22 composition of acquisition policy and signed artifact verification.

The pipeline accepts caller-supplied acquisition receipts and bytes. It never
downloads, opens, or dereferences evidence. No artifact bytes are returned.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from imia.w27_20_evidence_artifact_verification import (
    verify_witness_evidence_artifacts,
)
from imia.w27_21_evidence_acquisition_policy import (
    validate_evidence_acquisition,
)

PIPELINE_SCHEMA = "imia.w27-22-governed-evidence-acquisition-verification.v1"


def verify_governed_evidence_acquisition(
    *,
    witnesses: Sequence[Mapping[str, Any]],
    acquisition_records: Sequence[Mapping[str, Any]],
    allowed_hosts: Sequence[str],
    allowed_content_types: Sequence[str] = (
        "application/pdf",
        "application/json",
        "text/plain",
    ),
    maximum_artifact_bytes: int = 10_000_000,
    required_dimensions: Sequence[str] | None = None,
    minimum_distinct_operational_domains: int = 2,
) -> dict[str, Any]:
    """Apply W27.21 acquisition policy then W27.20 signed digest verification.

    The acquisition receipt's expected digest is only a preliminary integrity
    check. Acceptance additionally requires that the bytes match the digest in
    an Ed25519-attestation accepted by W27.19. The set of acquired references
    must exactly equal the set of signed references; unreferenced extras fail.
    """
    acquisition = validate_evidence_acquisition(
        acquisition_records=acquisition_records,
        allowed_hosts=allowed_hosts,
        allowed_content_types=allowed_content_types,
        maximum_artifact_bytes=maximum_artifact_bytes,
    )
    if not acquisition.get("valid"):
        return _result(
            valid=False,
            acquisition_valid=False,
            signed_content_valid=False,
            acquisition=acquisition,
            signed=None,
            errors=["acquisition policy rejected the supplied batch"],
        )

    signed = verify_witness_evidence_artifacts(
        witnesses=witnesses,
        evidence_artifacts=acquisition["accepted_artifacts"],
        required_dimensions=required_dimensions,
        minimum_distinct_operational_domains=minimum_distinct_operational_domains,
    )
    signed_refs = {
        check["evidence_ref"]
        for witness in signed.get("witness_results", [])
        for check in witness.get("artifact_checks", [])
    }
    acquired_refs = set(acquisition["accepted_artifacts"])
    unexpected = sorted(acquired_refs - signed_refs)
    missing = sorted(signed_refs - acquired_refs)
    exact_coverage = not unexpected and not missing
    valid = bool(signed.get("valid")) and exact_coverage
    errors = list(signed.get("errors", []))
    if unexpected:
        errors.append("acquisition batch contains unreferenced evidence artifacts")
    if missing:
        errors.append("acquisition batch does not cover every signed evidence reference")
    return _result(
        valid=valid,
        acquisition_valid=True,
        signed_content_valid=bool(signed.get("valid")),
        acquisition=acquisition,
        signed=signed,
        errors=errors,
        unexpected_references=unexpected,
        missing_references=missing,
    )


def _result(
    *,
    valid: bool,
    acquisition_valid: bool,
    signed_content_valid: bool,
    acquisition: Mapping[str, Any],
    signed: Mapping[str, Any] | None,
    errors: list[str],
    unexpected_references: list[str] | None = None,
    missing_references: list[str] | None = None,
) -> dict[str, Any]:
    return {
        "schema": PIPELINE_SCHEMA,
        "valid": valid,
        "acquisition_policy_valid": acquisition_valid,
        "signed_content_verification_valid": signed_content_valid,
        "exact_signed_reference_coverage": (
            not unexpected_references and not missing_references
            if signed is not None
            else False
        ),
        "accepted_artifact_count": (
            signed.get("verified_artifact_count", 0) if signed is not None else 0
        ),
        "acquisition_rejections": acquisition.get("rejected_records", []),
        "unexpected_references": unexpected_references or [],
        "missing_references": missing_references or [],
        "errors": errors,
        "network_access_performed": False,
        "artifact_bytes_returned": False,
        "source_authenticity_established": False,
        "tls_handshake_independently_verified": False,
        "acquisition_timestamp_trusted": False,
        "reviewer_identity_authenticated": False,
        "operational_domain_independence_established": False,
        "scientific_truth_established": False,
    }
