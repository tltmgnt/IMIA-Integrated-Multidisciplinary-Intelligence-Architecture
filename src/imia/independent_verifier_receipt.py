"""Cryptographically signed receipts for independent verifier executions.

A valid signature authenticates that the holder of an allowlisted key signed the
receipt bytes. It does not prove that the declared execution occurred, that the
key holder is the named person, or that the result is mathematically correct.
"""
from __future__ import annotations

import base64
import binascii
import hashlib
import json
from datetime import datetime
from typing import Any

SCHEMA = "imia.independent-verifier-receipt.v1"
_REQUIRED = (
    "receipt_id", "run_id", "candidate_digest", "theorem_digest",
    "output_digest", "verifier_id", "verifier_key_id", "implementation_id",
    "environment_id", "toolchain", "dependency_digest", "command",
    "method", "method_difference", "started_at", "completed_at",
    "exit_code", "outcome",
)
_DIGEST_FIELDS = ("candidate_digest", "theorem_digest", "output_digest", "dependency_digest")


def canonical_receipt_bytes(receipt: dict[str, Any]) -> bytes:
    """Serialize the signed fields deterministically; the signature is excluded."""
    if not isinstance(receipt, dict):
        raise TypeError("receipt must be an object")
    unsigned = {key: value for key, value in receipt.items() if key != "signature"}
    return json.dumps(
        unsigned, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
        allow_nan=False,
    ).encode("utf-8")


def _timestamp(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed if parsed.tzinfo is not None else None


def validate_signed_verifier_receipt(
    receipt: Any,
    *,
    trusted_public_keys: dict[str, bytes],
    expected: dict[str, str],
    producer: dict[str, str],
) -> dict[str, Any]:
    """Validate Ed25519 signature, execution bindings, and declared separation.

    trusted_public_keys is a caller-controlled key-id -> raw Ed25519 public-key
    mapping. expected must bind run_id, candidate_digest, theorem_digest, and
    output_digest to the primary campaign record. producer must identify the
    primary operator, implementation, and environment.
    """
    errors: list[str] = []
    if not isinstance(receipt, dict):
        return _blocked(["receipt must be an object"])
    if not isinstance(trusted_public_keys, dict):
        return _blocked(["trusted_public_keys must be a caller-controlled mapping"])
    if not isinstance(expected, dict):
        return _blocked(["expected campaign bindings must be an object"])
    if not isinstance(producer, dict):
        return _blocked(["producer identity must be an object"])
    if receipt.get("schema") != SCHEMA:
        errors.append("unsupported receipt schema")
    string_fields = set(_REQUIRED) - {"command", "exit_code"}
    for field in _REQUIRED:
        value = receipt.get(field)
        if value is None or value == "" or value == [] or value == {}:
            errors.append(f"missing receipt field: {field}")
        elif field in string_fields and not isinstance(value, str):
            errors.append(f"{field} must be a string")
    for field in _DIGEST_FIELDS:
        value = receipt.get(field)
        if not isinstance(value, str) or len(value) != 64 or any(c not in "0123456789abcdef" for c in value):
            errors.append(f"{field} must be a lowercase SHA-256 digest")
    command = receipt.get("command")
    if not isinstance(command, list) or not command or any(not isinstance(part, str) or not part.strip() for part in command):
        errors.append("command must be a nonempty argument vector of nonempty strings")
    if type(receipt.get("exit_code")) is not int or receipt.get("exit_code") != 0:
        errors.append("exit_code must be integer zero")
    if receipt.get("outcome") != "SUCCESS":
        errors.append("outcome must be SUCCESS")
    if not isinstance(receipt.get("method"), str) or not receipt.get("method", "").strip():
        errors.append("method must be a nonempty string")
    if not isinstance(receipt.get("method_difference"), str) or not receipt.get("method_difference", "").strip():
        errors.append("method_difference must be a nonempty string")
    elif receipt.get("method_difference") == receipt.get("method"):
        errors.append("method_difference must differ from primary method")

    started = _timestamp(receipt.get("started_at"))
    completed = _timestamp(receipt.get("completed_at"))
    if started is None or completed is None:
        errors.append("started_at and completed_at must be timezone-aware ISO-8601 timestamps")
    elif completed < started:
        errors.append("completed_at must not precede started_at")

    bindings = ("run_id", "candidate_digest", "theorem_digest", "output_digest")
    for field in bindings:
        if not isinstance(expected.get(field), str) or not expected.get(field):
            errors.append(f"expected binding missing: {field}")
        elif receipt.get(field) != expected[field]:
            errors.append(f"receipt {field} does not match primary campaign record")

    separation = (
        ("verifier_id", "operator_id", "verifier must differ from primary operator"),
        ("implementation_id", "implementation_id", "verifier implementation must differ from primary implementation"),
        ("environment_id", "environment_id", "verifier environment must differ from primary environment"),
    )
    for receipt_field, producer_field, message in separation:
        primary = producer.get(producer_field)
        if not isinstance(primary, str) or not primary.strip():
            errors.append(f"producer identity missing: {producer_field}")
        elif receipt.get(receipt_field) == primary:
            errors.append(message)

    key_id = receipt.get("verifier_key_id")
    public_key = trusted_public_keys.get(key_id) if isinstance(key_id, str) else None
    if public_key is None:
        errors.append("verifier key is not in caller-controlled trust store")
    elif not isinstance(public_key, bytes) or len(public_key) != 32:
        errors.append("trusted Ed25519 public key must be 32 raw bytes")

    signature_text = receipt.get("signature")
    signature = None
    if not isinstance(signature_text, str) or not signature_text:
        errors.append("missing base64 Ed25519 signature")
    else:
        try:
            signature = base64.b64decode(signature_text, validate=True)
            if len(signature) != 64:
                errors.append("Ed25519 signature must decode to 64 bytes")
        except (binascii.Error, ValueError):
            errors.append("signature must be valid base64")

    if errors:
        return _blocked(errors)

    try:
        from cryptography.exceptions import InvalidSignature
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
        Ed25519PublicKey.from_public_bytes(public_key).verify(
            signature, canonical_receipt_bytes(receipt)
        )
    except ImportError:
        return _blocked(["cryptography package is required to verify Ed25519 receipts"])
    except (InvalidSignature, ValueError, TypeError):
        return _blocked(["Ed25519 signature verification failed"])

    return {
        "schema": SCHEMA,
        "status": "SIGNED_RECEIPT_VALID",
        "receipt_id": receipt["receipt_id"],
        "run_id": receipt["run_id"],
        "verifier_id": receipt["verifier_id"],
        "verifier_key_id": receipt["verifier_key_id"],
        "implementation_id": receipt["implementation_id"],
        "environment_id": receipt["environment_id"],
        "signature_valid": True,
        "bindings_valid": True,
        "declared_separation_valid": True,
        "execution_observed_by_validator": False,
        "mathematical_validity_established": False,
        "theorem_verified": False,
        "solution_claim": False,
        "receipt_digest": hashlib.sha256(canonical_receipt_bytes(receipt)).hexdigest(),
        "limitations": [
            "The signature proves that the corresponding private key signed these receipt bytes, not the real-world identity of its holder.",
            "A signed execution statement is an attestation; this validator does not observe or independently rerun the command.",
            "The trusted public-key registry and identity-to-key enrollment must be governed outside this module.",
            "Matching digests and a successful verifier process do not establish mathematical correctness or theorem resolution.",
        ],
    }


def _blocked(errors: list[str]) -> dict[str, Any]:
    return {
        "schema": SCHEMA, "status": "BLOCKED", "errors": errors,
        "signature_valid": False, "bindings_valid": False,
        "execution_observed_by_validator": False,
        "mathematical_validity_established": False,
        "theorem_verified": False, "solution_claim": False,
    }
