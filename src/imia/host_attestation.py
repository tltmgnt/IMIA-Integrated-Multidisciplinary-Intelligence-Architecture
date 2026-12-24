"""Validate externally signed attestations from separately administered verifier hosts.

This module verifies a host's signed statement and its binding to a W9.6 runner
receipt. It does not itself discover, provision, or remotely inspect a host.
Nonce replay prevention is only as strong as the caller's durable nonce store.
"""
from __future__ import annotations

import base64
import binascii
import hashlib
import json
from datetime import datetime, timezone
from typing import Any

SCHEMA = "imia.verifier-host-attestation.v1"
_REQUIRED = (
    "attestation_id", "host_id", "host_key_id", "runner_id", "run_id",
    "receipt_digest", "source_digest", "dependency_digest", "image_digest",
    "nonce", "issued_at", "expires_at",
)


def canonical_attestation_bytes(attestation: dict[str, Any]) -> bytes:
    """Return deterministic signed bytes, excluding the signature field."""
    if not isinstance(attestation, dict):
        raise TypeError("attestation must be an object")
    unsigned = {k: v for k, v in attestation.items() if k != "signature"}
    return json.dumps(
        unsigned, sort_keys=True, separators=(",", ":"),
        ensure_ascii=True, allow_nan=False,
    ).encode("utf-8")


def _parse_time(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed if parsed.tzinfo is not None else None


def validate_host_attestation(
    attestation: Any,
    *,
    trusted_host_keys: dict[str, bytes],
    expected: dict[str, str],
    consumed_nonces: set[str] | frozenset[str] = frozenset(),
    now: datetime | None = None,
    max_age_seconds: int = 300,
    max_validity_seconds: int = 600,
) -> dict[str, Any]:
    """Verify trust, freshness, anti-replay input, and exact workload bindings.

    The caller must persist a nonce as consumed atomically after successful
    validation. This pure validator cannot guarantee global replay prevention.
    """
    errors: list[str] = []
    if not isinstance(attestation, dict):
        return _blocked(["attestation must be an object"])
    if not isinstance(trusted_host_keys, dict):
        return _blocked(["trusted_host_keys must be a caller-controlled mapping"])
    if not isinstance(expected, dict):
        return _blocked(["expected workload bindings must be an object"])
    if not isinstance(consumed_nonces, (set, frozenset)):
        return _blocked(["consumed_nonces must be a set or frozenset"])
    if type(max_age_seconds) is not int or max_age_seconds < 0:
        return _blocked(["max_age_seconds must be a nonnegative integer"])
    if type(max_validity_seconds) is not int or max_validity_seconds < 1:
        return _blocked(["max_validity_seconds must be a positive integer"])

    if attestation.get("schema") != SCHEMA:
        errors.append("unsupported host-attestation schema")
    for field in _REQUIRED:
        value = attestation.get(field)
        if not isinstance(value, str) or not value.strip():
            errors.append(f"missing or invalid field: {field}")
    for field in ("receipt_digest", "source_digest", "dependency_digest"):
        value = attestation.get(field)
        if not isinstance(value, str) or len(value) != 64 or any(c not in "0123456789abcdef" for c in value):
            errors.append(f"{field} must be a lowercase SHA-256 digest")
    image = attestation.get("image_digest")
    if not isinstance(image, str) or len(image) != 64 or any(c not in "0123456789abcdef" for c in image):
        errors.append("image_digest must be a lowercase SHA-256 digest without a prefix")
    nonce = attestation.get("nonce")
    if isinstance(nonce, str) and nonce in consumed_nonces:
        errors.append("attestation nonce has already been consumed")

    for field in ("host_id", "runner_id", "run_id", "receipt_digest", "source_digest", "dependency_digest", "image_digest"):
        value = expected.get(field)
        if not isinstance(value, str) or not value:
            errors.append(f"expected binding missing: {field}")
        elif attestation.get(field) != value:
            errors.append(f"attestation {field} does not match expected workload")

    issued = _parse_time(attestation.get("issued_at"))
    expires = _parse_time(attestation.get("expires_at"))
    reference = now or datetime.now(timezone.utc)
    if reference.tzinfo is None:
        errors.append("now must be timezone-aware")
    if issued is None or expires is None:
        errors.append("issued_at and expires_at must be timezone-aware ISO-8601 timestamps")
    elif reference.tzinfo is not None:
        age = (reference - issued).total_seconds()
        validity = (expires - issued).total_seconds()
        if age < -30 or age > max_age_seconds:
            errors.append("attestation is not within the permitted freshness window")
        if validity <= 0 or validity > max_validity_seconds:
            errors.append("attestation validity interval is invalid or too long")
        if reference > expires:
            errors.append("attestation has expired")

    key_id = attestation.get("host_key_id")
    public_key = trusted_host_keys.get(key_id) if isinstance(key_id, str) else None
    if public_key is None:
        errors.append("host key is not in the caller-controlled trust store")
    elif not isinstance(public_key, bytes) or len(public_key) != 32:
        errors.append("trusted Ed25519 host key must be 32 raw bytes")

    encoded = attestation.get("signature")
    signature = None
    if not isinstance(encoded, str) or not encoded:
        errors.append("missing base64 Ed25519 host signature")
    else:
        try:
            signature = base64.b64decode(encoded, validate=True)
            if len(signature) != 64:
                errors.append("Ed25519 signature must decode to 64 bytes")
        except (binascii.Error, ValueError):
            errors.append("signature must be valid base64")

    if errors:
        return _blocked(errors)
    try:
        from cryptography.exceptions import InvalidSignature
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
        signed_bytes = canonical_attestation_bytes(attestation)
        Ed25519PublicKey.from_public_bytes(public_key).verify(signature, signed_bytes)
    except ImportError:
        return _blocked(["cryptography package is required for Ed25519 verification"])
    except (InvalidSignature, ValueError, TypeError):
        return _blocked(["host-attestation signature verification failed"])

    return {
        "schema": SCHEMA,
        "status": "HOST_ATTESTATION_VALID",
        "attestation_id": attestation["attestation_id"],
        "host_id": attestation["host_id"],
        "runner_id": attestation["runner_id"],
        "run_id": attestation["run_id"],
        "host_signature_valid": True,
        "trusted_host_key": True,
        "freshness_valid": True,
        "workload_bindings_valid": True,
        "nonce_replay_checked_against_supplied_set": True,
        "nonce_consumed_persistently": False,
        "attestation_digest": hashlib.sha256(signed_bytes).hexdigest(),
        "independent_host_established": False,
        "theorem_verified": False,
        "solution_claim": False,
        "limitations": [
            "The caller must atomically persist the nonce after acceptance; this function alone cannot prevent concurrent or cross-process replay.",
            "A trusted key authenticates a key holder, not a physical host or its administrator; enrollment and revocation require external governance.",
            "A host signature is an attestation, not remote hardware measurement or independent observation by this validator.",
            "A valid host attestation and successful verifier receipt do not establish mathematical correctness.",
        ],
    }


def _blocked(errors: list[str]) -> dict[str, Any]:
    return {
        "schema": SCHEMA,
        "status": "BLOCKED",
        "errors": errors,
        "host_signature_valid": False,
        "workload_bindings_valid": False,
        "independent_host_established": False,
        "theorem_verified": False,
        "solution_claim": False,
    }
