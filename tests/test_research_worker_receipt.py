import base64

import pytest

cryptography = pytest.importorskip("cryptography")
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

from imia.research_worker_receipt import (
    WORKER_RECEIPT_SCHEMA,
    WorkerReceiptAuthenticationError,
    canonical_worker_receipt_bytes,
    validate_signed_worker_receipt,
)


def _signed_receipt():
    private_key = Ed25519PrivateKey.generate()
    public_key = private_key.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
    receipt = {
        "schema": WORKER_RECEIPT_SCHEMA,
        "session_id": "session-1",
        "task_id": "task-1",
        "attempt": 1,
        "idempotency_key": "k" * 64,
        "payload_digest": "a" * 64,
        "worker_id": "worker-a",
        "effect_digest": "b" * 64,
        "outcome": "COMMITTED",
        "worker_key_id": "worker-key-1",
    }
    receipt["signature"] = base64.b64encode(
        private_key.sign(canonical_worker_receipt_bytes(receipt))
    ).decode("ascii")
    expected = {key: value for key, value in receipt.items() if key not in {"schema", "signature"}}
    return receipt, expected, {"worker-key-1": public_key}


def test_valid_signature_authenticates_exact_dispatch_bindings():
    receipt, expected, keys = _signed_receipt()
    result = validate_signed_worker_receipt(
        receipt, trusted_public_keys=keys, expected=expected,
    )
    assert result["status"] == "SIGNED_WORKER_RECEIPT_VALID"
    assert result["signature_valid"] is True
    assert result["external_effect_truth_established"] is False


def test_tampered_effect_digest_is_rejected_even_with_original_signature():
    receipt, expected, keys = _signed_receipt()
    receipt["effect_digest"] = "c" * 64
    expected["effect_digest"] = "c" * 64
    with pytest.raises(WorkerReceiptAuthenticationError, match="signature is invalid"):
        validate_signed_worker_receipt(receipt, trusted_public_keys=keys, expected=expected)


def test_unknown_key_is_rejected():
    receipt, expected, _ = _signed_receipt()
    with pytest.raises(WorkerReceiptAuthenticationError, match="trust store"):
        validate_signed_worker_receipt(receipt, trusted_public_keys={}, expected=expected)


def test_wrong_dispatch_binding_is_rejected():
    receipt, expected, keys = _signed_receipt()
    expected["task_id"] = "other-task"
    with pytest.raises(WorkerReceiptAuthenticationError, match="does not match"):
        validate_signed_worker_receipt(receipt, trusted_public_keys=keys, expected=expected)


def test_signature_field_is_required_and_base64_valid():
    receipt, expected, keys = _signed_receipt()
    receipt["signature"] = "not-base64!"
    with pytest.raises(WorkerReceiptAuthenticationError, match="base64"):
        validate_signed_worker_receipt(receipt, trusted_public_keys=keys, expected=expected)
