from datetime import datetime, timedelta, timezone
import base64

import pytest

from imia.host_attestation import SCHEMA, canonical_attestation_bytes
from imia.host_trust_store import HostTrustStoreError, SQLiteHostTrustStore

pytest.importorskip("cryptography")
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey


def _signed_fixture():
    now = datetime(2026, 12, 24, 12, 0, tzinfo=timezone.utc)
    private = Ed25519PrivateKey.generate()
    public = private.public_key().public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )
    att = {
        "schema": SCHEMA, "attestation_id": "att-store-1",
        "host_id": "host-a", "host_key_id": "key-a", "runner_id": "runner-a",
        "run_id": "run-a", "receipt_digest": "a" * 64,
        "source_digest": "b" * 64, "dependency_digest": "c" * 64,
        "image_digest": "d" * 64, "nonce": "one-time-nonce",
        "issued_at": (now - timedelta(seconds=5)).isoformat(),
        "expires_at": (now + timedelta(seconds=60)).isoformat(),
    }
    att["signature"] = base64.b64encode(
        private.sign(canonical_attestation_bytes(att))
    ).decode("ascii")
    expected = {k: att[k] for k in (
        "host_id", "runner_id", "run_id", "receipt_digest", "source_digest",
        "dependency_digest", "image_digest",
    )}
    return now, private, public, att, expected


def test_enroll_validate_and_atomically_consume_nonce(tmp_path):
    now, _, public, att, expected = _signed_fixture()
    db_path = tmp_path / "trust.sqlite"
    store = SQLiteHostTrustStore(db_path)
    store.enroll_host_key(key_id="key-a", host_id="host-a", public_key=public, actor="admin-1")

    result = store.validate_and_consume(att, expected=expected, now=now)
    assert result["status"] == "HOST_ATTESTATION_VALID"
    assert result["nonce_consumed_persistently"] is True

    reopened = SQLiteHostTrustStore(db_path)
    replay = reopened.validate_and_consume(att, expected=expected, now=now)
    assert replay["status"] == "BLOCKED"
    assert "consumed" in replay["errors"][0]


def test_revoked_key_is_rejected(tmp_path):
    now, _, public, att, expected = _signed_fixture()
    store = SQLiteHostTrustStore(tmp_path / "trust.sqlite")
    store.enroll_host_key(key_id="key-a", host_id="host-a", public_key=public, actor="admin")
    assert store.revoke_host_key(key_id="key-a", actor="security-admin") is True
    result = store.validate_and_consume(att, expected=expected, now=now)
    assert result["status"] == "BLOCKED"
    assert "revoked" in result["errors"][0]


def test_key_id_cannot_be_silently_reenrolled(tmp_path):
    _, _, public, _, _ = _signed_fixture()
    store = SQLiteHostTrustStore(tmp_path / "trust.sqlite")
    store.enroll_host_key(key_id="key-a", host_id="host-a", public_key=public, actor="admin")
    with pytest.raises(Exception):
        store.enroll_host_key(key_id="key-a", host_id="host-a", public_key=public, actor="admin")


def test_rejects_key_host_identity_mismatch(tmp_path):
    now, _, public, att, expected = _signed_fixture()
    store = SQLiteHostTrustStore(tmp_path / "trust.sqlite")
    store.enroll_host_key(key_id="key-a", host_id="different-host", public_key=public, actor="admin")
    result = store.validate_and_consume(att, expected=expected, now=now)
    assert result["status"] == "BLOCKED"
    assert "does not match" in result["errors"][0]


def test_bad_public_key_rejected(tmp_path):
    store = SQLiteHostTrustStore(tmp_path / "trust.sqlite")
    with pytest.raises(HostTrustStoreError):
        store.enroll_host_key(key_id="bad", host_id="host-a", public_key=b"short", actor="admin")


def test_nonce_store_persists_across_instances(tmp_path):
    now, _, public, att, expected = _signed_fixture()
    path = tmp_path / "trust.sqlite"
    first = SQLiteHostTrustStore(path)
    first.enroll_host_key(key_id="key-a", host_id="host-a", public_key=public, actor="admin")
    assert first.validate_and_consume(att, expected=expected, now=now)["status"] == "HOST_ATTESTATION_VALID"
    second = SQLiteHostTrustStore(path)
    assert "key-a" in second.active_host_keys()
    assert second.validate_and_consume(att, expected=expected, now=now)["status"] == "BLOCKED"
