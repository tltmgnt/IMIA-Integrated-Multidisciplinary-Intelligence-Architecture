"""Coordinator-signed, one-time challenge protocol for remote verifier hosts.

This module defines the cryptographic protocol boundary; it does not provide
network transport, host provisioning, or proof of physical host separation.
"""
from __future__ import annotations

import base64
import binascii
import hashlib
import json
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

SCHEMA = "imia.verifier-host-challenge.v1"
_BINDINGS = (
    "host_id", "runner_id", "run_id", "receipt_digest",
    "source_digest", "dependency_digest", "image_digest",
)


def _canonical(value: dict[str, Any]) -> bytes:
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"),
        ensure_ascii=True, allow_nan=False,
    ).encode("utf-8")


def _private_key(raw: bytes):
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    if not isinstance(raw, bytes) or len(raw) != 32:
        raise ValueError("coordinator private key must be 32 raw Ed25519 bytes")
    return Ed25519PrivateKey.from_private_bytes(raw)


def _public_key(raw: bytes):
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    if not isinstance(raw, bytes) or len(raw) != 32:
        raise ValueError("coordinator public key must be 32 raw Ed25519 bytes")
    return Ed25519PublicKey.from_public_bytes(raw)


def _aware_now(now: datetime | None) -> datetime:
    value = now or datetime.now(timezone.utc)
    if value.tzinfo is None:
        raise ValueError("now must be timezone-aware")
    return value.astimezone(timezone.utc)


def issue_host_challenge(
    *,
    coordinator_private_key: bytes,
    expected: dict[str, str],
    ttl_seconds: int = 180,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Issue a fresh coordinator-signed challenge bound to one exact workload."""
    if not isinstance(expected, dict):
        raise ValueError("expected workload bindings must be an object")
    if type(ttl_seconds) is not int or not 1 <= ttl_seconds <= 600:
        raise ValueError("ttl_seconds must be an integer from 1 through 600")
    for field in _BINDINGS:
        value = expected.get(field)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"expected binding missing or invalid: {field}")
    issued = _aware_now(now)
    challenge = {
        "schema": SCHEMA,
        "challenge_id": str(uuid.uuid4()),
        "nonce": secrets.token_urlsafe(32),
        **{field: expected[field] for field in _BINDINGS},
        "issued_at": issued.isoformat(),
        "expires_at": (issued + timedelta(seconds=ttl_seconds)).isoformat(),
    }
    signature = _private_key(coordinator_private_key).sign(_canonical(challenge))
    challenge["coordinator_signature"] = base64.b64encode(signature).decode("ascii")
    return challenge


def verify_host_challenge(
    challenge: Any,
    *,
    coordinator_public_key: bytes,
    expected: dict[str, str],
    now: datetime | None = None,
    clock_skew_seconds: int = 30,
) -> dict[str, Any]:
    """Verify coordinator signature, freshness, and exact challenge bindings."""
    errors: list[str] = []
    if not isinstance(challenge, dict):
        return {"status": "BLOCKED", "errors": ["challenge must be an object"]}
    if not isinstance(expected, dict):
        return {"status": "BLOCKED", "errors": ["expected bindings must be an object"]}
    if type(clock_skew_seconds) is not int or not 0 <= clock_skew_seconds <= 300:
        return {"status": "BLOCKED", "errors": ["clock_skew_seconds must be 0 through 300"]}
    if challenge.get("schema") != SCHEMA:
        errors.append("unsupported challenge schema")
    for field in ("challenge_id", "nonce", *_BINDINGS, "issued_at", "expires_at"):
        if not isinstance(challenge.get(field), str) or not challenge[field].strip():
            errors.append(f"missing or invalid challenge field: {field}")
    for field in _BINDINGS:
        if challenge.get(field) != expected.get(field):
            errors.append(f"challenge {field} does not match expected workload")
    issued = None
    expires = None
    try:
        issued = datetime.fromisoformat(challenge["issued_at"].replace("Z", "+00:00"))
        expires = datetime.fromisoformat(challenge["expires_at"].replace("Z", "+00:00"))
        if issued.tzinfo is None or expires.tzinfo is None:
            raise ValueError
    except (KeyError, TypeError, ValueError):
        errors.append("challenge timestamps must be timezone-aware ISO-8601")
    try:
        reference = _aware_now(now)
    except ValueError as exc:
        errors.append(str(exc))
        reference = datetime.now(timezone.utc)
    if issued is not None and expires is not None and issued.tzinfo and expires.tzinfo:
        issued = issued.astimezone(timezone.utc)
        expires = expires.astimezone(timezone.utc)
        if expires <= issued or (expires - issued).total_seconds() > 600:
            errors.append("challenge validity interval is invalid")
        if reference < issued - timedelta(seconds=clock_skew_seconds):
            errors.append("challenge was issued in the future")
        if reference > expires:
            errors.append("challenge has expired")
    encoded = challenge.get("coordinator_signature")
    signature = None
    if not isinstance(encoded, str):
        errors.append("missing coordinator signature")
    else:
        try:
            signature = base64.b64decode(encoded, validate=True)
            if len(signature) != 64:
                errors.append("coordinator signature must be 64 bytes")
        except (binascii.Error, ValueError):
            errors.append("coordinator signature must be valid base64")
    if errors:
        return {"status": "BLOCKED", "errors": errors}
    unsigned = {key: value for key, value in challenge.items() if key != "coordinator_signature"}
    try:
        _public_key(coordinator_public_key).verify(signature, _canonical(unsigned))
    except ImportError:
        return {"status": "BLOCKED", "errors": ["cryptography package is required"]}
    except Exception:
        return {"status": "BLOCKED", "errors": ["coordinator challenge signature verification failed"]}
    return {
        "status": "CHALLENGE_VALID",
        "challenge_id": challenge["challenge_id"],
        "nonce": challenge["nonce"],
        "challenge_digest": hashlib.sha256(_canonical(challenge)).hexdigest(),
        "coordinator_signature_valid": True,
        "workload_bindings_valid": True,
        "freshness_valid": True,
    }


def validate_challenge_response(
    challenge: Any,
    attestation: Any,
    *,
    coordinator_public_key: bytes,
    trust_store: Any,
    expected: dict[str, str],
    now: datetime | None = None,
    max_age_seconds: int = 300,
    max_validity_seconds: int = 600,
) -> dict[str, Any]:
    """Validate a challenge-bound host response and atomically consume its nonce.

    The supplied trust_store must implement W9.8 validate_and_consume. The
    response must be signed by the enrolled host key and echo the challenge ID,
    nonce, and digest. Durable nonce consumption is delegated to that store.
    """
    challenge_result = verify_host_challenge(
        challenge, coordinator_public_key=coordinator_public_key,
        expected=expected, now=now,
    )
    if challenge_result.get("status") != "CHALLENGE_VALID":
        return {
            "status": "BLOCKED",
            "errors": challenge_result.get("errors", ["challenge validation failed"]),
            "nonce_consumed_persistently": False,
            "theorem_verified": False,
            "solution_claim": False,
        }
    if not isinstance(attestation, dict):
        return {
            "status": "BLOCKED", "errors": ["attestation must be an object"],
            "nonce_consumed_persistently": False,
            "theorem_verified": False, "solution_claim": False,
        }
    bindings = {
        **{field: expected[field] for field in _BINDINGS},
        "nonce": challenge_result["nonce"],
    }
    errors = []
    if attestation.get("challenge_id") != challenge_result["challenge_id"]:
        errors.append("attestation challenge_id does not match issued challenge")
    if attestation.get("challenge_digest") != challenge_result["challenge_digest"]:
        errors.append("attestation challenge_digest does not match issued challenge")
    for field, value in bindings.items():
        if attestation.get(field) != value:
            errors.append(f"attestation {field} does not match challenge")
    if errors:
        return {
            "status": "BLOCKED", "errors": errors,
            "nonce_consumed_persistently": False,
            "theorem_verified": False, "solution_claim": False,
        }
    result = trust_store.validate_and_consume(
        attestation, expected=expected, now=now,
        max_age_seconds=max_age_seconds,
        max_validity_seconds=max_validity_seconds,
    )
    result["challenge_signature_valid"] = True
    result["challenge_response_bound"] = result.get("status") == "HOST_ATTESTATION_VALID"
    result["remote_transport_observed"] = False
    result["independent_host_established"] = False
    result["theorem_verified"] = False
    result["solution_claim"] = False
    return result
