import base64
from datetime import datetime, timezone
from hashlib import sha256

import pytest

from imia.tic_replay_governance import ReplayAuditRecord, BackendEnvironment
from imia.tic_replay_durable import (
    BackendAttestation, SQLiteTICReplayAuditLedger, verify_backend_attestation,
)
from imia.trust_roots import TrustRootRecord
from imia.trust_root_store import DurableTrustRootStore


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



def versioned_registry(*, revoked_at=None, revocation_mode="retroactive"):
    from imia.trust_roots import TrustRootRecord, TrustRootRegistry

    registry = TrustRootRegistry()
    registry.register(TrustRootRecord(
        "root-1", 1, "kms://unit-test/root-1", ("TEST-SIG",),
        "2026-12-01T00:00:00Z", revoked_at=revoked_at,
        revocation_mode=revocation_mode,
    ))
    return registry


def test_versioned_attestation_resolves_exact_registry_version_and_external_key():
    env = environment()
    att = BackendAttestation(
        "att-v1", env.backend_id, env.digest(), "root-1", "TEST-SIG",
        "2026-12-22T00:00:00Z", "2027-01-01T00:00:00Z",
        base64.b64encode(b"signature").decode(), trust_root_version=1,
    )
    resolved = []
    result = verify_backend_attestation(
        att, env, {}, verifier,
        now=datetime(2026, 12, 23, tzinfo=timezone.utc),
        trust_root_registry=versioned_registry(),
        key_resolver=lambda reference: resolved.append(reference) or b"trusted-key",
    )
    assert result["verified"]
    assert result["trust_root_version"] == 1
    assert result["trust_root_record_sha256"]
    assert resolved == ["kms://unit-test/root-1"]


def test_versioned_attestation_fails_closed_without_registry_or_key_resolver():
    env = environment()
    att = BackendAttestation(
        "att-v1", env.backend_id, env.digest(), "root-1", "TEST-SIG",
        "2026-12-22T00:00:00Z", "2027-01-01T00:00:00Z",
        base64.b64encode(b"signature").decode(), trust_root_version=1,
    )
    result = verify_backend_attestation(
        att, env, {"root-1": b"trusted-key"}, verifier,
        now=datetime(2026, 12, 23, tzinfo=timezone.utc),
    )
    assert not result["verified"]
    assert any("requires trust-root registry" in error for error in result["errors"])


def test_versioned_attestation_rejects_unknown_version_before_key_resolution():
    env = environment()
    att = BackendAttestation(
        "att-v2", env.backend_id, env.digest(), "root-1", "TEST-SIG",
        "2026-12-22T00:00:00Z", "2027-01-01T00:00:00Z",
        base64.b64encode(b"signature").decode(), trust_root_version=2,
    )
    called = []
    result = verify_backend_attestation(
        att, env, {}, verifier,
        now=datetime(2026, 12, 23, tzinfo=timezone.utc),
        trust_root_registry=versioned_registry(),
        key_resolver=lambda reference: called.append(reference) or b"trusted-key",
    )
    assert not result["verified"]
    assert not called
    assert any("unknown trust-root" in error for error in result["errors"])


def test_versioned_attestation_enforces_revocation_before_key_resolution():
    env = environment()
    att = BackendAttestation(
        "att-v1", env.backend_id, env.digest(), "root-1", "TEST-SIG",
        "2026-12-22T00:00:00Z", "2027-01-01T00:00:00Z",
        base64.b64encode(b"signature").decode(), trust_root_version=1,
    )
    called = []
    result = verify_backend_attestation(
        att, env, {}, verifier,
        now=datetime(2026, 12, 24, tzinfo=timezone.utc),
        trust_root_registry=versioned_registry(revoked_at="2026-12-23T00:00:00Z"),
        key_resolver=lambda reference: called.append(reference) or b"trusted-key",
    )
    assert not result["verified"]
    assert not called
    assert any("revoked" in error for error in result["errors"])


def test_versioned_attestation_enforces_algorithm_allowlist():
    env = environment()
    att = BackendAttestation(
        "att-v1", env.backend_id, env.digest(), "root-1", "OTHER-SIG",
        "2026-12-22T00:00:00Z", "2027-01-01T00:00:00Z",
        base64.b64encode(b"signature").decode(), trust_root_version=1,
    )
    called = []
    result = verify_backend_attestation(
        att, env, {}, verifier,
        now=datetime(2026, 12, 23, tzinfo=timezone.utc),
        trust_root_registry=versioned_registry(),
        key_resolver=lambda reference: called.append(reference) or b"trusted-key",
    )
    assert not result["verified"]
    assert not called
    assert any("algorithm is not allowed" in error for error in result["errors"])


def test_versioned_root_version_is_bound_into_signed_payload():
    env = environment()
    legacy = attestation(env)
    versioned = BackendAttestation(
        "att-v1", env.backend_id, env.digest(), "root-1", "TEST-SIG",
        "2026-12-22T00:00:00Z", "2027-01-01T00:00:00Z",
        base64.b64encode(b"signature").decode(), trust_root_version=1,
    )
    assert "trust_root_version" not in legacy.payload()
    assert versioned.payload()["trust_root_version"] == 1

    captured = []

    def capture_verifier(root, payload, signature, algorithm):
        import json
        captured.append(json.loads(payload))
        return verifier(root, payload, signature, algorithm)

    result = verify_backend_attestation(
        versioned, env, {}, capture_verifier,
        now=datetime(2026, 12, 23, tzinfo=timezone.utc),
        trust_root_registry=versioned_registry(),
        key_resolver=lambda reference: b"trusted-key",
    )
    assert result["verified"]
    assert captured[0]["trust_root_version"] == 1


@pytest.mark.parametrize("version", [0, -1, True, "1"])
def test_invalid_trust_root_version_is_rejected(version):
    env = environment()
    att = BackendAttestation(
        "att-invalid", env.backend_id, env.digest(), "root-1", "TEST-SIG",
        "2026-12-22T00:00:00Z", "2027-01-01T00:00:00Z",
        base64.b64encode(b"signature").decode(), trust_root_version=version,
    )
    result = verify_backend_attestation(
        att, env, {"root-1": b"trusted-key"}, verifier,
        now=datetime(2026, 12, 23, tzinfo=timezone.utc),
    )
    assert not result["verified"]
    assert any("trust_root_version" in error for error in result["errors"])


def test_invalid_backend_attestation_does_not_resolve_external_key():
    env = environment()
    att = BackendAttestation(
        "att-invalid-backend", "different-backend", env.digest(), "root-1",
        "TEST-SIG", "2026-12-22T00:00:00Z", "2027-01-01T00:00:00Z",
        base64.b64encode(b"signature").decode(), trust_root_version=1,
    )
    resolved = []
    result = verify_backend_attestation(
        att, env, {}, verifier,
        now=datetime(2026, 12, 23, tzinfo=timezone.utc),
        trust_root_registry=versioned_registry(),
        key_resolver=lambda reference: resolved.append(reference) or b"trusted-key",
    )
    assert not result["verified"]
    assert not resolved
    assert any("backend_id does not match" in error for error in result["errors"])



def test_versioned_attestation_resolves_from_durable_registry_after_reopen(tmp_path):
    env = environment()
    database = tmp_path / "durable-trust-roots.sqlite"
    store = DurableTrustRootStore(database)
    store.register("backend-attestations", TrustRootRecord(
        "root-1", 1, "kms://unit-test/root-1", ("TEST-SIG",),
        "2026-12-01T00:00:00Z",
    ))
    reopened = DurableTrustRootStore(database)
    att = BackendAttestation(
        "att-durable", env.backend_id, env.digest(), "root-1", "TEST-SIG",
        "2026-12-22T00:00:00Z", "2027-01-01T00:00:00Z",
        base64.b64encode(b"signature").decode(), trust_root_version=1,
    )
    resolved = []
    result = verify_backend_attestation(
        att, env, {}, verifier,
        now=datetime(2026, 12, 23, tzinfo=timezone.utc),
        trust_root_store=reopened,
        trust_root_store_id="backend-attestations",
        key_resolver=lambda reference: resolved.append(reference) or b"trusted-key",
    )
    assert result["verified"]
    assert result["trust_root_version"] == 1
    assert result["trust_root_record_sha256"]
    assert resolved == ["kms://unit-test/root-1"]


def test_unversioned_attestation_cannot_bypass_supplied_durable_registry(tmp_path):
    env = environment()
    store = DurableTrustRootStore(tmp_path / "durable-trust-roots.sqlite")
    result = verify_backend_attestation(
        attestation(env), env, {"root-1": b"trusted-key"}, verifier,
        now=datetime(2026, 12, 23, tzinfo=timezone.utc),
        trust_root_store=store,
        trust_root_store_id="backend-attestations",
    )
    assert not result["verified"]
    assert any("requires trust_root_version" in error for error in result["errors"])
