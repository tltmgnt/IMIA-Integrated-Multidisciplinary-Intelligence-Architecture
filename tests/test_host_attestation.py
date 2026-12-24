from datetime import datetime, timedelta, timezone
import base64

import pytest

from imia.host_attestation import (
    SCHEMA, canonical_attestation_bytes, validate_host_attestation,
)

cryptography = pytest.importorskip("cryptography")
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey


def _fixture():
    now = datetime(2026, 12, 24, 12, 0, tzinfo=timezone.utc)
    private = Ed25519PrivateKey.generate()
    public = private.public_key().public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )
    attestation = {
        "schema": SCHEMA,
        "attestation_id": "att-001",
        "host_id": "host-west-02",
        "host_key_id": "host-key-02",
        "runner_id": "runner-02",
        "run_id": "campaign-42",
        "receipt_digest": "a" * 64,
        "source_digest": "b" * 64,
        "dependency_digest": "c" * 64,
        "image_digest": "d" * 64,
        "nonce": "nonce-unique-001",
        "issued_at": (now - timedelta(seconds=10)).isoformat(),
        "expires_at": (now + timedelta(seconds=90)).isoformat(),
    }
    attestation["signature"] = base64.b64encode(
        private.sign(canonical_attestation_bytes(attestation))
    ).decode("ascii")
    expected = {k: attestation[k] for k in (
        "host_id", "runner_id", "run_id", "receipt_digest",
        "source_digest", "dependency_digest", "image_digest",
    )}
    return now, attestation, expected, {"host-key-02": public}


def test_accepts_trusted_fresh_attestation_bound_to_runner_receipt():
    now, attestation, expected, keys = _fixture()
    result = validate_host_attestation(
        attestation, trusted_host_keys=keys, expected=expected, now=now,
    )
    assert result["status"] == "HOST_ATTESTATION_VALID"
    assert result["host_signature_valid"] is True
    assert result["independent_host_established"] is False
    assert result["theorem_verified"] is False


def test_rejects_untrusted_host_key():
    now, attestation, expected, _ = _fixture()
    result = validate_host_attestation(
        attestation, trusted_host_keys={}, expected=expected, now=now,
    )
    assert result["status"] == "BLOCKED"
    assert any("trust store" in error for error in result["errors"])


def test_rejects_workload_receipt_substitution():
    now, attestation, expected, keys = _fixture()
    expected["receipt_digest"] = "e" * 64
    result = validate_host_attestation(
        attestation, trusted_host_keys=keys, expected=expected, now=now,
    )
    assert result["status"] == "BLOCKED"
    assert any("receipt_digest" in error for error in result["errors"])


def test_rejects_tampered_signed_payload():
    now, attestation, expected, keys = _fixture()
    attestation["host_id"] = "attacker-host"
    result = validate_host_attestation(
        attestation, trusted_host_keys=keys, expected=expected, now=now,
    )
    assert result["status"] == "BLOCKED"


def test_rejects_replayed_nonce():
    now, attestation, expected, keys = _fixture()
    result = validate_host_attestation(
        attestation, trusted_host_keys=keys, expected=expected,
        consumed_nonces={attestation["nonce"]}, now=now,
    )
    assert result["status"] == "BLOCKED"
    assert any("consumed" in error for error in result["errors"])


def test_rejects_stale_or_expired_attestation():
    now, attestation, expected, keys = _fixture()
    result = validate_host_attestation(
        attestation, trusted_host_keys=keys, expected=expected,
        now=now + timedelta(hours=1),
    )
    assert result["status"] == "BLOCKED"


def test_rejects_overlong_validity_window():
    now, attestation, expected, keys = _fixture()
    attestation["expires_at"] = (now + timedelta(hours=2)).isoformat()
    attestation["signature"] = base64.b64encode(
        Ed25519PrivateKey.generate().sign(b"wrong key")
    ).decode("ascii")
    result = validate_host_attestation(
        attestation, trusted_host_keys=keys, expected=expected, now=now,
    )
    assert result["status"] == "BLOCKED"
