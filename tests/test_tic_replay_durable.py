import base64
from datetime import datetime, timezone
from hashlib import sha256

import pytest

from imia.tic_replay_governance import ReplayAuditRecord, BackendEnvironment
from imia.tic_replay_durable import (
    BackendAttestation, SQLiteTICReplayAuditLedger, verify_backend_attestation,
)


def record(replay_id="r1"):
    digest = sha256(b"x").hexdigest()
    return ReplayAuditRecord(replay_id, "finding", digest, "artifact", digest,
                             digest, "backend", digest, "start", "end",
                             "REPRODUCED", digest)


def environment():
    return BackendEnvironment(
        "backend", "solver", "1.2", "Python 3.12", "linux",
        sha256(b"deps").hexdigest(), "operator", "2026-12-23T00:00:00Z",
        executable_sha256=sha256(b"exe").hexdigest())


def attestation(env, *, expires="2027-01-01T00:00:00Z"):
    return BackendAttestation(
        "att-1", env.backend_id, env.digest(), "root-1", "TEST-SIG",
        "2026-12-22T00:00:00Z", expires, base64.b64encode(b"signature").decode())


def verifier(root, payload, signature, algorithm):
    return root == b"trusted-key" and payload and signature == b"signature" and algorithm == "TEST-SIG"


def test_sqlite_ledger_survives_reopen_and_verifies(tmp_path):
    path = tmp_path / "audit.sqlite3"
    ledger = SQLiteTICReplayAuditLedger(path)
    ledger.append(record())
    checkpoint = ledger.checkpoint()
    reopened = SQLiteTICReplayAuditLedger(path)
    assert reopened.verify()["valid"]
    assert reopened.verify(checkpoint)["rollback_detected"] is False
    assert len(reopened.export_records()) == 1


def test_sqlite_ledger_rejects_duplicate_replay_id(tmp_path):
    ledger = SQLiteTICReplayAuditLedger(tmp_path / "audit.sqlite3")
    ledger.append(record())
    with pytest.raises(Exception):
        ledger.append(record())


def test_sqlite_ledger_detects_truncation_against_external_checkpoint(tmp_path):
    ledger = SQLiteTICReplayAuditLedger(tmp_path / "audit.sqlite3")
    ledger.append(record("r1"))
    ledger.append(record("r2"))
    checkpoint = ledger.checkpoint()
    with ledger._connect() as connection:
        connection.execute("DELETE FROM replay_audit WHERE replay_id = ?", ("r2",))
    result = ledger.verify(checkpoint)
    assert result["rollback_detected"]
    assert not result["valid"]


def test_attestation_requires_configured_trust_root():
    env = environment()
    result = verify_backend_attestation(
        attestation(env), env, {}, verifier,
        now=datetime(2026, 12, 23, tzinfo=timezone.utc))
    assert not result["verified"]
    assert any("trust root" in e for e in result["errors"])


def test_attestation_verifies_only_through_supplied_callback():
    env = environment()
    result = verify_backend_attestation(
        attestation(env), env, {"root-1": b"trusted-key"}, verifier,
        now=datetime(2026, 12, 23, tzinfo=timezone.utc))
    assert result["verified"]
    assert result["trust_root_id"] == "root-1"


def test_expired_attestation_is_rejected():
    env = environment()
    result = verify_backend_attestation(
        attestation(env, expires="2026-12-23T00:00:00Z"),
        env, {"root-1": b"trusted-key"}, verifier,
        now=datetime(2026, 12, 24, tzinfo=timezone.utc))
    assert not result["verified"]
    assert any("expired" in e for e in result["errors"])


def test_wrong_signature_is_rejected():
    env = environment()
    result = verify_backend_attestation(
        attestation(env), env, {"root-1": b"untrusted"}, verifier,
        now=datetime(2026, 12, 23, tzinfo=timezone.utc))
    assert not result["verified"]
