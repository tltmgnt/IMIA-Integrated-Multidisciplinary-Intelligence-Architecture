"""Ed25519 authentication for durable worker execution receipts.

A valid signature authenticates receipt bytes to a caller-enrolled key. It does
not independently prove that a worker performed the declared external effect.
"""
from __future__ import annotations

import base64
import binascii
import hashlib
import json
from typing import Any

WORKER_RECEIPT_SCHEMA = "imia.signed-worker-execution-receipt.v1"
_REQUIRED = (
    "schema", "session_id", "task_id", "attempt", "idempotency_key",
    "payload_digest", "worker_id", "effect_digest", "outcome", "worker_key_id",
)


class WorkerReceiptAuthenticationError(ValueError):
    """Raised when a worker receipt is not authenticated or correctly bound."""


def canonical_worker_receipt_bytes(receipt: dict[str, Any]) -> bytes:
    """Return deterministic signed bytes, excluding only the signature field."""
    if not isinstance(receipt, dict):
        raise TypeError("receipt must be an object")
    unsigned = {key: value for key, value in receipt.items() if key != "signature"}
    try:
        return json.dumps(
            unsigned, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
            allow_nan=False,
        ).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise WorkerReceiptAuthenticationError("receipt must contain canonical JSON values") from exc


def validate_signed_worker_receipt(
    receipt: Any,
    *,
    trusted_public_keys: dict[str, bytes],
    expected: dict[str, Any],
) -> dict[str, Any]:
    """Validate Ed25519 signature and exact dispatch/effect bindings.

    The trust mapping is supplied by the host; this module does not enroll,
    discover, or revoke keys. Public keys are raw 32-byte Ed25519 keys.
    """
    if not isinstance(receipt, dict):
        raise WorkerReceiptAuthenticationError("receipt must be an object")
    if not isinstance(trusted_public_keys, dict):
        raise WorkerReceiptAuthenticationError("trusted_public_keys must be a mapping")
    if not isinstance(expected, dict):
        raise WorkerReceiptAuthenticationError("expected bindings must be an object")
    missing = [field for field in _REQUIRED if field not in receipt]
    if missing:
        raise WorkerReceiptAuthenticationError(f"missing receipt fields: {', '.join(missing)}")
    if receipt.get("schema") != WORKER_RECEIPT_SCHEMA:
        raise WorkerReceiptAuthenticationError("unsupported signed worker receipt schema")
    for field in ("session_id", "task_id", "idempotency_key", "worker_id", "worker_key_id"):
        if not isinstance(receipt.get(field), str) or not receipt[field].strip():
            raise WorkerReceiptAuthenticationError(f"{field} must be a nonempty string")
    if type(receipt.get("attempt")) is not int or receipt["attempt"] < 1:
        raise WorkerReceiptAuthenticationError("attempt must be a positive integer")
    for field in ("payload_digest", "effect_digest"):
        value = receipt.get(field)
        if not isinstance(value, str) or len(value) != 64 or any(
            char not in "0123456789abcdef" for char in value
        ):
            raise WorkerReceiptAuthenticationError(f"{field} must be a lowercase SHA-256 digest")
    if receipt.get("outcome") != "COMMITTED":
        raise WorkerReceiptAuthenticationError("outcome must be COMMITTED")
    for field in _REQUIRED:
        if field == "schema":
            continue
        if field not in expected or receipt.get(field) != expected[field]:
            raise WorkerReceiptAuthenticationError(f"receipt {field} does not match durable dispatch")
    key_id = receipt["worker_key_id"]
    public_key = trusted_public_keys.get(key_id)
    if not isinstance(public_key, bytes) or len(public_key) != 32:
        raise WorkerReceiptAuthenticationError("worker key is not in the caller-controlled trust store")
    signature_text = receipt.get("signature")
    if not isinstance(signature_text, str) or not signature_text:
        raise WorkerReceiptAuthenticationError("missing base64 Ed25519 signature")
    try:
        signature = base64.b64decode(signature_text, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise WorkerReceiptAuthenticationError("signature must be valid base64") from exc
    if len(signature) != 64:
        raise WorkerReceiptAuthenticationError("Ed25519 signature must decode to 64 bytes")
    try:
        from cryptography.exceptions import InvalidSignature
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
        Ed25519PublicKey.from_public_bytes(public_key).verify(
            signature, canonical_worker_receipt_bytes(receipt)
        )
    except ImportError as exc:
        raise WorkerReceiptAuthenticationError(
            "cryptography package is required to validate signed worker receipts"
        ) from exc
    except (InvalidSignature, ValueError, TypeError) as exc:
        raise WorkerReceiptAuthenticationError("Ed25519 worker receipt signature is invalid") from exc
    return {
        "status": "SIGNED_WORKER_RECEIPT_VALID",
        "worker_key_id": key_id,
        "worker_id": receipt["worker_id"],
        "receipt_digest": hashlib.sha256(canonical_worker_receipt_bytes(receipt)).hexdigest(),
        "signature_valid": True,
        "dispatch_bindings_valid": True,
        "external_effect_truth_established": False,
        "worker_identity_independently_established": False,
    }
