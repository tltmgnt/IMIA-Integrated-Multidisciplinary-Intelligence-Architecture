"""Fail-closed eligibility gate for independently controlled reproductions.

This gate authenticates a signed verification packet against externally
provided trust registries and checks separation/provenance declarations.
It does not itself establish that an organization or execution was truly
independent; external governance review remains mandatory.
"""
from __future__ import annotations

import re
from collections.abc import Mapping
from datetime import datetime
from typing import Any

from .signed_verification import validate_signed_independent_verification

INDEPENDENT_REPRODUCTION_PACKET_SCHEMA = "imia.independent-reproduction-packet/1.0"
_SHA256 = re.compile(r"^[0-9a-f]{64}$")


def _is_aware_iso8601(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed if parsed.tzinfo is not None and parsed.utcoffset() is not None else None


def validate_independent_reproduction_packet(
    packet: Mapping[str, Any],
    *,
    trusted_verifier_keys: Mapping[str, Mapping[str, str]],
    trusted_reproduction_registry: Mapping[str, Mapping[str, Any]],
) -> dict[str, Any]:
    """Validate a signed reproduction packet against external trust registries.

    Returns ELIGIBLE_FOR_EXTERNAL_REVIEW only when all cryptographic,
    separation, provenance, execution-control, and timestamp checks pass.
    It never returns a verified-independence or claim-promotion status.
    """
    errors: list[str] = []
    if not isinstance(packet, Mapping):
        return {
            "valid": False,
            "status": "INCOMPLETE",
            "errors": ["packet must be an object"],
            "claim_promotion": False,
            "independent_reproduction_verified": False,
        }
    record = dict(packet)
    if record.get("packet_schema") != INDEPENDENT_REPRODUCTION_PACKET_SCHEMA:
        errors.append("unsupported independent reproduction packet schema")

    signature_result = validate_signed_independent_verification(record, trusted_verifier_keys)
    if not signature_result.get("valid"):
        errors.extend(f"signature: {item}" for item in signature_result.get("errors", []))

    for field in ("problem_id", "method_id", "candidate_organization_id",
                  "verifier_organization_id", "external_review_reference"):
        value = record.get(field)
        if not isinstance(value, str) or not value.strip():
            errors.append(f"{field} must be a non-empty string")

    candidate_org = record.get("candidate_organization_id")
    verifier_org = record.get("verifier_organization_id")
    if isinstance(candidate_org, str) and isinstance(verifier_org, str) and candidate_org == verifier_org:
        errors.append("candidate and verifier organizations must differ")

    key_id = record.get("verifier_key_id")
    registry_entry = trusted_reproduction_registry.get(key_id) if isinstance(key_id, str) else None
    if not isinstance(registry_entry, Mapping):
        errors.append("verifier key is not enrolled in the external reproduction registry")
    else:
        if registry_entry.get("organization_id") != verifier_org:
            errors.append("verifier organization does not match the external registry")
        if registry_entry.get("approved_for_reproduction") is not True:
            errors.append("verifier organization is not approved for reproduction review")
        allowed_problems = registry_entry.get("approved_problem_ids")
        if isinstance(allowed_problems, list) and record.get("problem_id") not in allowed_problems:
            errors.append("verifier registry scope does not include this problem")

    digest_fields = (
        "candidate_source_sha256",
        "verifier_source_sha256",
        "dependency_lock_sha256",
        "execution_environment_sha256",
        "execution_log_sha256",
    )
    for field in digest_fields:
        if not isinstance(record.get(field), str) or not _SHA256.fullmatch(record[field]):
            errors.append(f"{field} must be a lowercase SHA-256 digest")
    candidate_source = record.get("candidate_source_sha256")
    verifier_source = record.get("verifier_source_sha256")
    if isinstance(candidate_source, str) and candidate_source == verifier_source:
        errors.append("candidate and verifier source digests must differ")

    if record.get("execution_control") != "VERIFIER_CONTROLLED":
        errors.append("execution_control must be VERIFIER_CONTROLLED")
    if record.get("candidate_artifact_received_before_execution") is not True:
        errors.append("candidate_artifact_received_before_execution must be true")
    if record.get("conflict_of_interest_reviewed") is not True:
        errors.append("conflict_of_interest_reviewed must be true")
    if record.get("conflict_of_interest_found") is not False:
        errors.append("conflict_of_interest_found must be explicitly false")
    if record.get("outcome") != "MATCH":
        errors.append("independent reproduction packet must report MATCH")

    received = _is_aware_iso8601(record.get("candidate_artifact_received_at"))
    started = _is_aware_iso8601(record.get("execution_started_at"))
    completed = _is_aware_iso8601(record.get("execution_completed_at"))
    for name, value in (
        ("candidate_artifact_received_at", received),
        ("execution_started_at", started),
        ("execution_completed_at", completed),
    ):
        if value is None:
            errors.append(f"{name} must be a timezone-aware ISO-8601 timestamp")
    if received is not None and started is not None and received > started:
        errors.append("candidate artifact must be received before verifier execution starts")
    if started is not None and completed is not None and completed < started:
        errors.append("execution_completed_at must not precede execution_started_at")

    valid = not errors
    return {
        "valid": valid,
        "status": "ELIGIBLE_FOR_EXTERNAL_REVIEW" if valid else "INCOMPLETE",
        "errors": errors,
        "signature_verified": bool(signature_result.get("signature_verified")),
        "trusted_verifier_enrollment_verified": isinstance(registry_entry, Mapping)
            and registry_entry.get("approved_for_reproduction") is True
            and registry_entry.get("organization_id") == verifier_org,
        "independent_reproduction_verified": False,
        "claim_promotion": False,
        "requires_external_independence_review": True,
        "limitations": [
            "A valid signature authenticates the signed packet to an enrolled key, not the truth of its declarations.",
            "Organization identifiers and execution-control declarations require external audit.",
            "ELIGIBLE_FOR_EXTERNAL_REVIEW is not an accepted independent reproduction.",
            "No mathematical claim, convergence statement, error bound, or theorem is promoted.",
        ],
    }
