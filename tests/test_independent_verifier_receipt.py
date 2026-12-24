import base64
from copy import deepcopy
from datetime import datetime, timedelta, timezone

import pytest

crypto = pytest.importorskip("cryptography")
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from imia.independent_verifier_receipt import (
    SCHEMA, canonical_receipt_bytes, validate_signed_verifier_receipt,
)

NOW = datetime(2026, 12, 24, 12, 0, tzinfo=timezone.utc)


@pytest.fixture
def signed_case():
    private = Ed25519PrivateKey.generate()
    public = private.public_key().public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )
    receipt = {
        "schema": SCHEMA,
        "receipt_id": "receipt-001",
        "run_id": "run-001",
        "candidate_digest": "a" * 64,
        "theorem_digest": "b" * 64,
        "output_digest": "c" * 64,
        "verifier_id": "verifier-B",
        "verifier_key_id": "key-B",
        "implementation_id": "implementation-B",
        "environment_id": "environment-B",
        "toolchain": "python-3.11",
        "dependency_digest": "d" * 64,
        "command": ["python", "-m", "pytest", "tests/test_target.py"],
        "method": "independent interval arithmetic",
        "method_difference": "primary used symbolic algebra",
        "started_at": NOW.isoformat(),
        "completed_at": (NOW + timedelta(seconds=3)).isoformat(),
        "exit_code": 0,
        "outcome": "SUCCESS",
    }
    receipt["signature"] = base64.b64encode(
        private.sign(canonical_receipt_bytes(receipt))
    ).decode("ascii")
    expected = {
        "run_id": "run-001", "candidate_digest": "a" * 64,
        "theorem_digest": "b" * 64, "output_digest": "c" * 64,
    }
    producer = {
        "operator_id": "operator-A",
        "implementation_id": "implementation-A",
        "environment_id": "environment-A",
    }
    return receipt, {"key-B": public}, expected, producer, private


def assess(case, receipt=None, keys=None, expected=None, producer=None):
    original, trust, bindings, primary, _ = case
    return validate_signed_verifier_receipt(
        receipt if receipt is not None else original,
        trusted_public_keys=keys if keys is not None else trust,
        expected=expected if expected is not None else bindings,
        producer=producer if producer is not None else primary,
    )


def test_valid_signed_receipt_is_authenticated_but_not_proof(signed_case):
    result = assess(signed_case)
    assert result["status"] == "SIGNED_RECEIPT_VALID"
    assert result["signature_valid"] is True
    assert result["execution_observed_by_validator"] is False
    assert result["mathematical_validity_established"] is False
    assert result["theorem_verified"] is False


def test_tampered_signed_field_fails(signed_case):
    receipt = deepcopy(signed_case[0])
    receipt["outcome"] = "FAILED"
    assert assess(signed_case, receipt)["status"] == "BLOCKED"


def test_unknown_key_fails_closed(signed_case):
    assert assess(signed_case, keys={})["status"] == "BLOCKED"


def test_wrong_campaign_binding_fails(signed_case):
    expected = dict(signed_case[2], theorem_digest="e" * 64)
    result = assess(signed_case, expected=expected)
    assert result["status"] == "BLOCKED"
    assert any("theorem_digest" in error for error in result["errors"])


@pytest.mark.parametrize(("field", "value", "message"), [
    ("verifier_id", "operator-A", "verifier must differ"),
    ("implementation_id", "implementation-A", "implementation must differ"),
    ("environment_id", "environment-A", "environment must differ"),
])
def test_nonindependent_receipt_is_rejected(signed_case, field, value, message):
    receipt = deepcopy(signed_case[0])
    receipt[field] = value
    # Re-sign altered fields to isolate the independence check.
    private = signed_case[4]
    receipt["signature"] = base64.b64encode(
        private.sign(canonical_receipt_bytes(receipt))
    ).decode("ascii")
    result = assess(signed_case, receipt)
    assert result["status"] == "BLOCKED"
    assert any(message in error for error in result["errors"])


def test_nonzero_exit_is_rejected_even_if_signed(signed_case):
    receipt = deepcopy(signed_case[0])
    receipt["exit_code"] = 1
    receipt["signature"] = base64.b64encode(
        signed_case[4].sign(canonical_receipt_bytes(receipt))
    ).decode("ascii")
    assert assess(signed_case, receipt)["status"] == "BLOCKED"


def test_signature_is_bound_to_exact_receipt(signed_case):
    receipt = deepcopy(signed_case[0])
    receipt["toolchain"] = "different-toolchain"
    assert assess(signed_case, receipt)["status"] == "BLOCKED"


def test_unsigned_receipt_is_rejected(signed_case):
    receipt = deepcopy(signed_case[0])
    receipt.pop("signature")
    result = assess(signed_case, receipt)
    assert result["status"] == "BLOCKED"
    assert any("signature" in error for error in result["errors"])


def test_malformed_trust_inputs_fail_closed(signed_case):
    receipt, keys, expected, producer, _ = signed_case
    assert validate_signed_verifier_receipt(
        receipt, trusted_public_keys=None, expected=expected, producer=producer
    )["status"] == "BLOCKED"
    assert validate_signed_verifier_receipt(
        receipt, trusted_public_keys=keys, expected=None, producer=producer
    )["status"] == "BLOCKED"
    assert validate_signed_verifier_receipt(
        receipt, trusted_public_keys=keys, expected=expected, producer=None
    )["status"] == "BLOCKED"


def test_non_string_identity_field_fails_closed(signed_case):
    receipt = deepcopy(signed_case[0])
    receipt["verifier_id"] = 123
    result = assess(signed_case, receipt)
    assert result["status"] == "BLOCKED"
    assert any("verifier_id must be a string" in error for error in result["errors"])
