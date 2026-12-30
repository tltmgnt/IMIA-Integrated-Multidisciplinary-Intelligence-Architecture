from __future__ import annotations

import copy
import sqlite3
from concurrent.futures import ThreadPoolExecutor

import pytest

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from imia.idvn_signed_policy_state import (
    IDVNPolicyStateError,
    accept_idvn_policy_successor,
    read_idvn_policy_head,
    reconcile_external_pin,
    verify_idvn_policy_head_pin,
)
from imia.w27_2_key_trust_policy import TRUST_POLICY_SCHEMA
from imia.w27_3_signed_policy_history import create_signed_policy_snapshot


def _policy():
    return {"schema": TRUST_POLICY_SCHEMA, "policy_id": "policy-anti-rollback",
            "keys": []}


def _snapshot(root, sequence, previous=None):
    return create_signed_policy_snapshot(
        policy=_policy(), sequence=sequence,
        issued_at="2026-12-01T00:00:00Z", expires_at="2027-12-31T00:00:00Z",
        root_private_key=root, previous_snapshot_sha256=previous,
    )


def _accept(db, root, history, sequence, digest):
    return accept_idvn_policy_successor(
        database=db, snapshots=history, trusted_root_public_key=root.public_key(),
        verification_time="2026-12-30T00:00:00Z",
        pinned_sequence=sequence, pinned_snapshot_sha256=digest,
    )


def test_genesis_and_successor_are_durably_pinned(tmp_path):
    root = Ed25519PrivateKey.generate()
    db = tmp_path / "idvn-policy.sqlite3"
    first = _snapshot(root, 1)
    accepted = _accept(db, root, [first], 0, None)
    assert accepted["accepted"] is True
    assert accepted["external_anchor_update_required"] is True
    assert read_idvn_policy_head(database=db, trusted_root_public_key=root.public_key())["sequence"] == 1
    assert verify_idvn_policy_head_pin(
        database=db, trusted_root_public_key=root.public_key(),
        pinned_sequence=1, pinned_snapshot_sha256=first["snapshot_sha256"],
    )["valid"]
    second = _snapshot(root, 2, first["snapshot_sha256"])
    accepted = _accept(db, root, [first, second], 1, first["snapshot_sha256"])
    assert accepted["sequence"] == 2


def test_rejects_stale_external_pin_rollback_and_wrong_successor(tmp_path):
    root = Ed25519PrivateKey.generate()
    db = tmp_path / "idvn-policy.sqlite3"
    first = _snapshot(root, 1)
    _accept(db, root, [first], 0, None)
    second = _snapshot(root, 2, first["snapshot_sha256"])
    with pytest.raises(IDVNPolicyStateError, match="differs"):
        _accept(db, root, [first, second], 0, None)
    third = _snapshot(root, 3, first["snapshot_sha256"])
    with pytest.raises(IDVNPolicyStateError, match="exactly"):
        _accept(db, root, [first, second, third], 1, first["snapshot_sha256"])


def test_invalid_signature_or_fork_does_not_advance_head(tmp_path):
    root = Ed25519PrivateKey.generate()
    db = tmp_path / "idvn-policy.sqlite3"
    first = _snapshot(root, 1)
    bad = copy.deepcopy(first)
    bad["policy"]["policy_id"] = "tampered"
    with pytest.raises(IDVNPolicyStateError, match="invalid"):
        _accept(db, root, [bad], 0, None)
    assert read_idvn_policy_head(database=db, trusted_root_public_key=root.public_key())["sequence"] == 0


def test_database_loss_is_detected_against_external_pin(tmp_path):
    root = Ed25519PrivateKey.generate()
    db = tmp_path / "idvn-policy.sqlite3"
    first = _snapshot(root, 1)
    _accept(db, root, [first], 0, None)
    db.unlink()
    result = verify_idvn_policy_head_pin(
        database=db, trusted_root_public_key=root.public_key(),
        pinned_sequence=1, pinned_snapshot_sha256=first["snapshot_sha256"],
    )
    assert not result["valid"]
    assert result["rollback_or_state_loss_detected"]


def test_rejects_invalid_genesis_pin_and_in_memory_store(tmp_path):
    root = Ed25519PrivateKey.generate()
    first = _snapshot(root, 1)
    with pytest.raises(IDVNPolicyStateError, match="genesis pin"):
        _accept(tmp_path / "state.sqlite3", root, [first], 0, "f" * 64)
    with pytest.raises(IDVNPolicyStateError, match="filesystem"):
        _accept(":memory:", root, [first], 0, None)



def test_interrupted_external_anchor_update_is_reported_not_performed(tmp_path):
    root = Ed25519PrivateKey.generate()
    db = tmp_path / "idvn-policy.sqlite3"
    first = _snapshot(root, 1)
    _accept(db, root, [first], 0, None)
    second = _snapshot(root, 2, first["snapshot_sha256"])
    # Simulate local commit succeeded but the independent external anchor update did not.
    accepted = _accept(db, root, [first, second], 1, first["snapshot_sha256"])
    assert accepted["accepted"]
    result = reconcile_external_pin(
        database=db, snapshots=[first, second],
        trusted_root_public_key=root.public_key(),
        verification_time="2026-12-30T00:00:00Z",
        pinned_sequence=1, pinned_snapshot_sha256=first["snapshot_sha256"],
    )
    assert result["status"] == "EXTERNAL_PIN_UPDATE_REQUIRED"
    assert result["automatic_anchor_mutation"] is False
    assert result["proposed_external_pin"]["sequence"] == 2


def test_concurrent_duplicate_successor_acceptance_has_single_winner(tmp_path):
    root = Ed25519PrivateKey.generate()
    db = tmp_path / "idvn-policy.sqlite3"
    first = _snapshot(root, 1)
    _accept(db, root, [first], 0, None)
    second = _snapshot(root, 2, first["snapshot_sha256"])

    def attempt():
        try:
            return _accept(db, root, [first, second], 1, first["snapshot_sha256"])["accepted"]
        except (IDVNPolicyStateError, OSError, sqlite3.Error):
            return False

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: attempt(), range(2)))
    assert results.count(True) == 1
    assert read_idvn_policy_head(
        database=db, trusted_root_public_key=root.public_key()
    )["sequence"] == 2



def test_unknown_persistent_store_schema_fails_closed(tmp_path):
    root = Ed25519PrivateKey.generate()
    db = tmp_path / "idvn-policy.sqlite3"
    with sqlite3.connect(db) as connection:
        connection.execute(
            "CREATE TABLE idvn_policy_store_metadata "
            "(singleton INTEGER PRIMARY KEY, schema_id TEXT NOT NULL)"
        )
        connection.execute(
            "INSERT INTO idvn_policy_store_metadata VALUES (1, 'future.unknown.schema')"
        )
    with pytest.raises(IDVNPolicyStateError, match="unsupported"):
        read_idvn_policy_head(database=db, trusted_root_public_key=root.public_key())
