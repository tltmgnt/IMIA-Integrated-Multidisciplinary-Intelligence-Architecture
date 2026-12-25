from __future__ import annotations

import base64

import pytest

pytest.importorskip("cryptography")
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from imia.w27_2_key_trust_policy import TRUST_POLICY_SCHEMA
from imia.w27_3_signed_policy_history import create_signed_policy_snapshot
from imia.w27_4_durable_trust_state import (
    TrustStateError, accept_signed_policy_snapshot, read_trust_head,
    verify_trust_store_matches_pin,
)

def make_policy():
    return {"schema": TRUST_POLICY_SCHEMA, "policy_id": "policy-v1", "keys": [{
        "key_id": "runner-1", "algorithm": "Ed25519",
        "public_key_base64": base64.b64encode(b"k" * 32).decode(),
        "scopes": ["reproduction_attestation"],
        "not_before": "2026-01-01T00:00:00Z",
        "not_after": "2028-01-01T00:00:00Z", "revoked_at": None,
    }]}

def snapshot(root, sequence, previous=None):
    return create_signed_policy_snapshot(
        policy=make_policy(), sequence=sequence,
        issued_at=f"2026-12-{sequence:02d}T00:00:00Z",
        expires_at="2027-12-31T00:00:00Z", root_private_key=root,
        previous_snapshot_sha256=previous,
    )

def test_acceptance_persists_and_advances_external_pin(tmp_path):
    root = Ed25519PrivateKey.generate()
    db = tmp_path / "trust.sqlite"
    first = snapshot(root, 1)
    accepted = accept_signed_policy_snapshot(
        database=db, snapshot=first, trusted_root_public_key=root.public_key(),
        verification_time="2026-12-25T00:00:00Z",
        pinned_head_sequence=0, pinned_head_sha256=None)
    assert accepted["accepted"]
    assert accepted["next_external_pin"]["sequence"] == 1
    assert read_trust_head(database=db, trusted_root_public_key=root.public_key())["snapshot_sha256"] == first["snapshot_sha256"]
    assert verify_trust_store_matches_pin(
        database=db, trusted_root_public_key=root.public_key(),
        pinned_head_sequence=1, pinned_head_sha256=first["snapshot_sha256"])["valid"]

def test_replay_and_fork_are_rejected(tmp_path):
    root = Ed25519PrivateKey.generate()
    db = tmp_path / "trust.sqlite"
    first = snapshot(root, 1)
    accepted = accept_signed_policy_snapshot(
        database=db, snapshot=first, trusted_root_public_key=root.public_key(),
        verification_time="2026-12-25T00:00:00Z",
        pinned_head_sequence=0, pinned_head_sha256=None)
    pin = accepted["next_external_pin"]
    with pytest.raises(TrustStateError, match="exactly the next"):
        accept_signed_policy_snapshot(
            database=db, snapshot=first, trusted_root_public_key=root.public_key(),
            verification_time="2026-12-25T00:00:00Z",
            pinned_head_sequence=1, pinned_head_sha256=pin["snapshot_sha256"])
    fork = snapshot(root, 2, "f" * 64)
    with pytest.raises(TrustStateError, match="signed policy verification failed"):
        accept_signed_policy_snapshot(
            database=db, snapshot=fork, trusted_root_public_key=root.public_key(),
            verification_time="2026-12-25T00:00:00Z",
            pinned_head_sequence=1, pinned_head_sha256=pin["snapshot_sha256"])

def test_restored_or_deleted_database_is_detected_by_external_pin(tmp_path):
    root = Ed25519PrivateKey.generate()
    db = tmp_path / "trust.sqlite"
    first = snapshot(root, 1)
    accepted = accept_signed_policy_snapshot(
        database=db, snapshot=first, trusted_root_public_key=root.public_key(),
        verification_time="2026-12-25T00:00:00Z",
        pinned_head_sequence=0, pinned_head_sha256=None)
    pin = accepted["next_external_pin"]
    db.unlink()
    result = verify_trust_store_matches_pin(
        database=db, trusted_root_public_key=root.public_key(),
        pinned_head_sequence=pin["sequence"], pinned_head_sha256=pin["snapshot_sha256"])
    assert not result["valid"]
    assert result["rollback_or_state_loss_detected"]

def test_database_state_must_match_external_pin(tmp_path):
    root = Ed25519PrivateKey.generate()
    db = tmp_path / "trust.sqlite"
    first = snapshot(root, 1)
    accept_signed_policy_snapshot(
        database=db, snapshot=first, trusted_root_public_key=root.public_key(),
        verification_time="2026-12-25T00:00:00Z",
        pinned_head_sequence=0, pinned_head_sha256=None)
    with pytest.raises(TrustStateError, match="differs from independently pinned"):
        accept_signed_policy_snapshot(
            database=db, snapshot=snapshot(root, 2, first["snapshot_sha256"]),
            trusted_root_public_key=root.public_key(), verification_time="2026-12-25T00:00:00Z",
            pinned_head_sequence=0, pinned_head_sha256=None)

def test_memory_database_is_not_accepted():
    root = Ed25519PrivateKey.generate()
    with pytest.raises(TrustStateError, match="filesystem database"):
        read_trust_head(database=":memory:", trusted_root_public_key=root.public_key())
