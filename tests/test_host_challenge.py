from __future__ import annotations

import base64
import hashlib
import json
from datetime import datetime, timedelta, timezone

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from imia.host_attestation import canonical_attestation_bytes
from imia.host_challenge import (
    issue_host_challenge, validate_challenge_response, verify_host_challenge,
)
from imia.host_trust_store import SQLiteHostTrustStore


@pytest.fixture
def keys():
    coordinator = Ed25519PrivateKey.generate()
    host = Ed25519PrivateKey.generate()
    raw = lambda key: key.private_bytes(
        serialization.Encoding.Raw, serialization.PrivateFormat.Raw,
        serialization.NoEncryption(),
    )
    public = lambda key: key.public_key().public_bytes(
        serialization.Encoding.Raw, serialization.PublicFormat.Raw,
    )
    return raw(coordinator), public(coordinator), raw(host), public(host)


@pytest.fixture
def expected():
    return {
        "host_id": "host-remote-01", "runner_id": "runner-01",
        "run_id": "campaign-001", "receipt_digest": "a" * 64,
        "source_digest": "b" * 64, "dependency_digest": "c" * 64,
        "image_digest": "d" * 64,
    }


def make_response(challenge, expected, host_private):
    unsigned = {
        "schema": "imia.verifier-host-attestation.v1",
        "attestation_id": "attestation-001",
        "host_key_id": "host-key-01",
        **expected,
        "nonce": challenge["nonce"],
        "issued_at": challenge["issued_at"],
        "expires_at": challenge["expires_at"],
        "challenge_id": challenge["challenge_id"],
        "challenge_digest": hashlib.sha256(json.dumps(
            challenge, sort_keys=True, separators=(",", ":"),
            ensure_ascii=True, allow_nan=False,
        ).encode()).hexdigest(),
    }
    signature = Ed25519PrivateKey.from_private_bytes(host_private).sign(
        canonical_attestation_bytes(unsigned)
    )
    return {**unsigned, "signature": base64.b64encode(signature).decode()}


def test_issue_and_verify_challenge(keys, expected):
    coordinator_private, coordinator_public, _, _ = keys
    now = datetime(2026, 12, 24, tzinfo=timezone.utc)
    challenge = issue_host_challenge(
        coordinator_private_key=coordinator_private, expected=expected,
        ttl_seconds=120, now=now,
    )
    result = verify_host_challenge(
        challenge, coordinator_public_key=coordinator_public,
        expected=expected, now=now + timedelta(seconds=10),
    )
    assert result["status"] == "CHALLENGE_VALID"
    assert result["nonce"] == challenge["nonce"]


def test_tampered_or_wrong_workload_challenge_rejected(keys, expected):
    coordinator_private, coordinator_public, _, _ = keys
    now = datetime(2026, 12, 24, tzinfo=timezone.utc)
    challenge = issue_host_challenge(
        coordinator_private_key=coordinator_private, expected=expected, now=now,
    )
    tampered = dict(challenge, run_id="different-run")
    assert verify_host_challenge(
        tampered, coordinator_public_key=coordinator_public,
        expected=expected, now=now,
    )["status"] == "BLOCKED"
    assert verify_host_challenge(
        challenge, coordinator_public_key=coordinator_public,
        expected={**expected, "run_id": "different-run"}, now=now,
    )["status"] == "BLOCKED"


def test_expired_challenge_rejected(keys, expected):
    coordinator_private, coordinator_public, _, _ = keys
    now = datetime(2026, 12, 24, tzinfo=timezone.utc)
    challenge = issue_host_challenge(
        coordinator_private_key=coordinator_private, expected=expected,
        ttl_seconds=10, now=now,
    )
    assert verify_host_challenge(
        challenge, coordinator_public_key=coordinator_public,
        expected=expected, now=now + timedelta(seconds=11),
    )["status"] == "BLOCKED"


def test_response_must_echo_challenge_and_is_atomically_consumed(tmp_path, keys, expected):
    coordinator_private, coordinator_public, host_private, host_public = keys
    now = datetime(2026, 12, 24, tzinfo=timezone.utc)
    challenge = issue_host_challenge(
        coordinator_private_key=coordinator_private, expected=expected,
        ttl_seconds=120, now=now,
    )
    response = make_response(challenge, expected, host_private)
    store = SQLiteHostTrustStore(tmp_path / "trust.db")
    store.enroll_host_key(
        key_id="host-key-01", host_id=expected["host_id"],
        public_key=host_public, actor="test",
    )
    result = validate_challenge_response(
        challenge, response, coordinator_public_key=coordinator_public,
        trust_store=store, expected=expected, now=now,
    )
    assert result["status"] == "HOST_ATTESTATION_VALID"
    assert result["nonce_consumed_persistently"] is True
    replay = validate_challenge_response(
        challenge, response, coordinator_public_key=coordinator_public,
        trust_store=store, expected=expected, now=now,
    )
    assert replay["status"] == "BLOCKED"


def test_response_with_wrong_challenge_digest_does_not_consume(keys, expected, tmp_path):
    coordinator_private, coordinator_public, host_private, host_public = keys
    now = datetime(2026, 12, 24, tzinfo=timezone.utc)
    challenge = issue_host_challenge(
        coordinator_private_key=coordinator_private, expected=expected, now=now,
    )
    response = make_response(challenge, expected, host_private)
    response["challenge_digest"] = "0" * 64
    store = SQLiteHostTrustStore(tmp_path / "trust.db")
    store.enroll_host_key(
        key_id="host-key-01", host_id=expected["host_id"],
        public_key=host_public, actor="test",
    )
    result = validate_challenge_response(
        challenge, response, coordinator_public_key=coordinator_public,
        trust_store=store, expected=expected, now=now,
    )
    assert result["status"] == "BLOCKED"
    assert result["nonce_consumed_persistently"] is False
    assert store.validate_and_consume(
        make_response(challenge, expected, host_private), expected=expected, now=now,
    )["status"] == "HOST_ATTESTATION_VALID"


def test_challenge_requires_bounded_ttl_and_aware_time(keys, expected):
    coordinator_private, _, _, _ = keys
    with pytest.raises(ValueError):
        issue_host_challenge(
            coordinator_private_key=coordinator_private, expected=expected,
            ttl_seconds=601,
        )
    with pytest.raises(ValueError):
        issue_host_challenge(
            coordinator_private_key=coordinator_private, expected=expected,
            now=datetime(2026, 12, 24),
        )
