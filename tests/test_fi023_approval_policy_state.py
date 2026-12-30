from __future__ import annotations

import copy

import pytest

from imia.approval_policy import create_signed_approval_policy_snapshot
from imia.approval_policy_state import (
    ApprovalPolicyStateError,
    accept_signed_approval_policy_snapshot,
    read_approval_policy_head,
    verify_approval_policy_store_matches_pin,
)

Ed25519PrivateKey = pytest.importorskip(
    "cryptography.hazmat.primitives.asymmetric.ed25519"
).Ed25519PrivateKey


def make_snapshot(root, *, sequence=1, previous=None, issued="2026-12-01T00:00:00Z"):
    return create_signed_approval_policy_snapshot(
        policy_id="approval-policy-main",
        sequence=sequence,
        issued_at=issued,
        expires_at="2027-12-31T00:00:00Z",
        active_receipt_key_id="receipt-active",
        allowed_receipt_key_ids=["receipt-active"],
        revoked_receipt_key_ids=[],
        root_private_key=root,
        previous_snapshot_sha256=previous,
    )


def accept(database, root, snapshot, *, sequence=0, digest=None):
    return accept_signed_approval_policy_snapshot(
        database=database,
        snapshot=snapshot,
        trusted_root_public_key=root.public_key(),
        verification_time="2026-12-30T00:00:00Z",
        pinned_head_sequence=sequence,
        pinned_head_sha256=digest,
    )


def test_genesis_acceptance_persists_head_and_returns_external_pin(tmp_path):
    root = Ed25519PrivateKey.generate()
    database = tmp_path / "approval-policy.sqlite3"
    snapshot = make_snapshot(root)
    result = accept(database, root, snapshot)
    assert result["accepted"] is True
    assert result["local_state_durable"] is True
    assert result["external_anchor_update_required"] is True
    assert result["database_itself_rollback_proof"] is False
    assert read_approval_policy_head(
        database=database, trusted_root_public_key=root.public_key()
    )["snapshot_sha256"] == snapshot["snapshot_sha256"]
    assert verify_approval_policy_store_matches_pin(
        database=database,
        trusted_root_public_key=root.public_key(),
        pinned_head_sequence=1,
        pinned_head_sha256=snapshot["snapshot_sha256"],
    )["valid"] is True


def test_successor_requires_exact_external_pin_and_advances_atomically(tmp_path):
    root = Ed25519PrivateKey.generate()
    database = tmp_path / "approval-policy.sqlite3"
    first = make_snapshot(root)
    accept(database, root, first)
    second = make_snapshot(
        root, sequence=2, previous=first["snapshot_sha256"]
    )
    result = accept(
        database, root, second, sequence=1, digest=first["snapshot_sha256"]
    )
    assert result["sequence"] == 2
    assert result["next_external_pin"] == {
        "sequence": 2,
        "snapshot_sha256": second["snapshot_sha256"],
    }


def test_stale_pin_fork_and_wrong_successor_are_rejected(tmp_path):
    root = Ed25519PrivateKey.generate()
    database = tmp_path / "approval-policy.sqlite3"
    first = make_snapshot(root)
    accept(database, root, first)
    fork = make_snapshot(root, sequence=2, previous="f" * 64)
    with pytest.raises(ApprovalPolicyStateError, match="predecessor"):
        accept(database, root, fork, sequence=1, digest=first["snapshot_sha256"])
    with pytest.raises(ApprovalPolicyStateError, match="differs"):
        accept(database, root, fork, sequence=0, digest=None)
    future = make_snapshot(root, sequence=3, previous=first["snapshot_sha256"])
    with pytest.raises(ApprovalPolicyStateError, match="exactly"):
        accept(database, root, future, sequence=1, digest=first["snapshot_sha256"])


def test_deleted_or_rolled_back_local_state_fails_closed(tmp_path):
    root = Ed25519PrivateKey.generate()
    database = tmp_path / "approval-policy.sqlite3"
    first = make_snapshot(root)
    accept(database, root, first)
    database.unlink()
    result = verify_approval_policy_store_matches_pin(
        database=database,
        trusted_root_public_key=root.public_key(),
        pinned_head_sequence=1,
        pinned_head_sha256=first["snapshot_sha256"],
    )
    assert result["valid"] is False
    assert result["rollback_or_state_loss_detected"] is True


def test_bad_signature_does_not_advance_local_head(tmp_path):
    root = Ed25519PrivateKey.generate()
    database = tmp_path / "approval-policy.sqlite3"
    snapshot = make_snapshot(root)
    tampered = copy.deepcopy(snapshot)
    tampered["active_receipt_key_id"] = "attacker-key"
    with pytest.raises(ApprovalPolicyStateError, match="verification failed"):
        accept(database, root, tampered)
    assert read_approval_policy_head(
        database=database, trusted_root_public_key=root.public_key()
    )["sequence"] == 0


def test_external_pin_shape_and_memory_database_are_rejected(tmp_path):
    root = Ed25519PrivateKey.generate()
    snapshot = make_snapshot(root)
    with pytest.raises(ApprovalPolicyStateError, match="genesis pin"):
        accept_signed_approval_policy_snapshot(
            database=tmp_path / "state.sqlite3",
            snapshot=snapshot,
            trusted_root_public_key=root.public_key(),
            verification_time="2026-12-30T00:00:00Z",
            pinned_head_sequence=0,
            pinned_head_sha256="a" * 64,
        )
    with pytest.raises(ApprovalPolicyStateError, match="filesystem"):
        accept_signed_approval_policy_snapshot(
            database=":memory:",
            snapshot=snapshot,
            trusted_root_public_key=root.public_key(),
            verification_time="2026-12-30T00:00:00Z",
            pinned_head_sequence=0,
            pinned_head_sha256=None,
        )
