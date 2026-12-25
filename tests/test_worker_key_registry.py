import pytest

pytest.importorskip("cryptography")
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

from imia.worker_key_registry import WorkerKeyRegistry, WorkerKeyRegistryConflict


def _public_key():
    return Ed25519PrivateKey.generate().public_key().public_bytes(
        Encoding.Raw, PublicFormat.Raw,
    )


def test_enroll_and_revoke_remove_key_from_active_trust_set(tmp_path):
    registry = WorkerKeyRegistry(tmp_path / "keys.sqlite3")
    key = _public_key()
    registry.enroll("key-1", key, actor="host-admin", reason="initial enrollment", expected_version=0)
    assert registry.trusted_public_keys() == {"key-1": key}
    registry.revoke("key-1", actor="host-admin", reason="routine rotation", expected_version=1)
    assert registry.trusted_public_keys() == {}
    assert registry.verify_history()["version"] == 2


def test_rotation_is_atomic_and_old_key_is_no_longer_trusted(tmp_path):
    registry = WorkerKeyRegistry(tmp_path / "rotate.sqlite3")
    old, new = _public_key(), _public_key()
    registry.enroll("old", old, actor="admin", reason="enroll", expected_version=0)
    result = registry.rotate(
        "old", "new", new, actor="admin", reason="rotate", expected_version=1,
    )
    assert result["registry_version"] == 2
    assert registry.trusted_public_keys() == {"new": new}
    assert registry.verify_history()["valid"] is True


def test_stale_version_and_reused_key_id_fail_closed(tmp_path):
    registry = WorkerKeyRegistry(tmp_path / "cas.sqlite3")
    registry.enroll("key", _public_key(), actor="admin", reason="enroll", expected_version=0)
    with pytest.raises(WorkerKeyRegistryConflict, match="stale"):
        registry.revoke("key", actor="admin", reason="revoke", expected_version=0)
    with pytest.raises(WorkerKeyRegistryConflict, match="cannot be reused"):
        registry.enroll("key", _public_key(), actor="admin", reason="again", expected_version=1)


def test_revoked_key_cannot_be_reactivated_or_rotated_again(tmp_path):
    registry = WorkerKeyRegistry(tmp_path / "no-reactivate.sqlite3")
    registry.enroll("key", _public_key(), actor="admin", reason="enroll", expected_version=0)
    registry.revoke("key", actor="admin", reason="compromised", expected_version=1)
    with pytest.raises(WorkerKeyRegistryConflict, match="only an active"):
        registry.revoke("key", actor="admin", reason="again", expected_version=2)



@pytest.mark.parametrize("tamper", ["status", "public_key", "actor", "reason"])
def test_projection_tampering_fails_history_and_trust_lookup(tmp_path, tamper):
    registry = WorkerKeyRegistry(tmp_path / f"tamper-{tamper}.sqlite3")
    original = _public_key()
    registry.enroll("key", original, actor="admin", reason="enroll", expected_version=0)
    with registry._connect() as connection:
        if tamper == "status":
            connection.execute("UPDATE worker_key_registry SET status='REVOKED' WHERE key_id='key'")
        elif tamper == "public_key":
            connection.execute("UPDATE worker_key_registry SET public_key=? WHERE key_id='key'", (_public_key(),))
        elif tamper == "actor":
            connection.execute("UPDATE worker_key_registry SET enrolled_by='attacker' WHERE key_id='key'")
        else:
            connection.execute("UPDATE worker_key_registry SET enrollment_reason='rewritten' WHERE key_id='key'")

    from imia.worker_key_registry import WorkerKeyRegistryError
    with pytest.raises(WorkerKeyRegistryError, match="projection"):
        registry.verify_history()
    with pytest.raises(WorkerKeyRegistryError, match="projection"):
        registry.trusted_public_keys()


def test_projection_replay_accepts_rotation_and_checks_both_key_rows(tmp_path):
    registry = WorkerKeyRegistry(tmp_path / "projection-rotation.sqlite3")
    old, new = _public_key(), _public_key()
    registry.enroll("old", old, actor="admin", reason="initial", expected_version=0)
    registry.rotate("old", "new", new, actor="admin", reason="rotation", expected_version=1)
    assert registry.verify_history()["valid"] is True
    assert registry.trusted_public_keys() == {"new": new}
    with registry._connect() as connection:
        connection.execute(
            "UPDATE worker_key_registry SET status='ACTIVE' WHERE key_id='old'"
        )
    from imia.worker_key_registry import WorkerKeyRegistryError
    with pytest.raises(WorkerKeyRegistryError, match="projection"):
        registry.trusted_public_keys()
