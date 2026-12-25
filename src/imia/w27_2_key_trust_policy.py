"""Explicit trust-policy evaluation for signed reproduction attestations."""
from __future__ import annotations

import base64
import binascii
from collections.abc import Mapping
from datetime import datetime
from typing import Any

from imia.w27_1_signed_attestation import verify_signed_reproduction_attestation

TRUST_POLICY_SCHEMA = "imia.w27-2-reproduction-key-trust-policy.v1"
REPRODUCTION_SCOPE = "reproduction_attestation"


class TrustPolicyError(ValueError):
    """Malformed or ambiguous caller-supplied trust policy."""


def _instant(value: Any, label: str) -> datetime:
    """Parse a timezone-aware ISO-8601 timestamp."""
    if not isinstance(value, str) or not value:
        raise TrustPolicyError(f"{label} must be an ISO-8601 timestamp")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise TrustPolicyError(f"{label} is not a valid ISO-8601 timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise TrustPolicyError(f"{label} must include a timezone")
    return parsed


def _entry(policy: Mapping[str, Any], key_id: str) -> Mapping[str, Any]:
    """Resolve one key and reject malformed or duplicate registry identifiers."""
    if policy.get("schema") != TRUST_POLICY_SCHEMA:
        raise TrustPolicyError("unsupported trust policy schema")
    policy_id = policy.get("policy_id")
    if not isinstance(policy_id, str) or not policy_id.strip():
        raise TrustPolicyError("policy_id must be a non-empty string")

    entries = policy.get("keys")
    if not isinstance(entries, list):
        raise TrustPolicyError("trust policy keys must be a list")

    by_id: dict[str, Mapping[str, Any]] = {}
    for item in entries:
        if not isinstance(item, Mapping):
            raise TrustPolicyError("every trust policy key entry must be a mapping")
        candidate_id = item.get("key_id")
        if not isinstance(candidate_id, str) or not candidate_id.strip():
            raise TrustPolicyError("every registry entry must have a non-empty key_id")
        if candidate_id in by_id:
            raise TrustPolicyError("key identifiers must be unique across the registry")
        by_id[candidate_id] = item

    if key_id not in by_id:
        raise TrustPolicyError("key identifier must resolve to exactly one registry entry")
    return by_id[key_id]


def verify_with_trust_policy(
    *,
    attestation: Mapping[str, Any],
    environment_snapshot: Mapping[str, Any],
    execution_evidence: Mapping[str, Any],
    trust_policy: Mapping[str, Any],
    verification_time: str,
    required_scope: str = REPRODUCTION_SCOPE,
) -> dict[str, Any]:
    """Evaluate caller-supplied key policy, then verify the signed evidence binding.

    Policy authorization and signature validity are reported separately: an
    authorized key can still present an invalid signature or mismatched record.
    """
    key_id = attestation.get("key_id") if isinstance(attestation, Mapping) else None
    errors: list[str] = []
    policy_authorized = False
    signature_valid = False

    try:
        if not isinstance(trust_policy, Mapping):
            raise TrustPolicyError("trust_policy must be a mapping")
        if not isinstance(key_id, str) or not key_id:
            raise TrustPolicyError("attestation key_id is missing")
        if not isinstance(required_scope, str) or not required_scope:
            raise TrustPolicyError("required_scope must be a non-empty string")

        now = _instant(verification_time, "verification_time")
        entry = _entry(trust_policy, key_id)

        if entry.get("algorithm") != "Ed25519":
            raise TrustPolicyError("registry entry must declare Ed25519")

        scopes = entry.get("scopes")
        if (
            not isinstance(scopes, list)
            or not scopes
            or any(not isinstance(scope, str) or not scope for scope in scopes)
        ):
            raise TrustPolicyError("registry scopes must be a non-empty list of strings")
        if required_scope not in scopes:
            raise TrustPolicyError("key is not authorized for the required scope")

        start = _instant(entry.get("not_before"), "not_before")
        end = _instant(entry.get("not_after"), "not_after")
        if start >= end:
            raise TrustPolicyError("key validity interval must be increasing")
        if now < start:
            raise TrustPolicyError("key is not yet valid at verification_time")
        if now >= end:
            raise TrustPolicyError("key is expired at verification_time")

        revoked_at = entry.get("revoked_at")
        if revoked_at is not None and _instant(revoked_at, "revoked_at") <= now:
            raise TrustPolicyError("key was revoked at or before verification_time")

        encoded = entry.get("public_key_base64")
        if not isinstance(encoded, str) or not encoded:
            raise TrustPolicyError("registry public_key_base64 is missing")
        try:
            raw = base64.b64decode(encoded, validate=True)
        except (ValueError, binascii.Error) as exc:
            raise TrustPolicyError("registry public key is not valid base64") from exc
        if len(raw) != 32:
            raise TrustPolicyError("Ed25519 public key must be exactly 32 bytes")

        try:
            from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
        except ImportError as exc:
            raise TrustPolicyError(
                "Ed25519 requires the optional cryptography dependency"
            ) from exc

        trusted_public_key = Ed25519PublicKey.from_public_bytes(raw)
        policy_authorized = True
        result = verify_signed_reproduction_attestation(
            attestation=attestation,
            environment_snapshot=environment_snapshot,
            execution_evidence=execution_evidence,
            trusted_public_key=trusted_public_key,
            expected_key_id=key_id,
        )
        signature_valid = bool(result.get("valid"))
        if not signature_valid:
            errors.extend(result.get("errors") or ["signature verification failed"])
    except (TrustPolicyError, TypeError, ValueError) as exc:
        errors.append(str(exc))

    valid = policy_authorized and signature_valid and not errors
    return {
        "valid": valid,
        "errors": errors,
        "key_id": key_id,
        "policy_id": trust_policy.get("policy_id") if isinstance(trust_policy, Mapping) else None,
        "required_scope": required_scope,
        "verification_time": verification_time,
        "key_authorized_by_supplied_policy": policy_authorized,
        "signature_valid": signature_valid,
        "trust_policy_publisher_authenticated": False,
        "key_owner_identity_authenticated": False,
        "trusted_timestamp_established": False,
        "host_identity_authenticated": False,
        "scientific_truth_established": False,
    }
