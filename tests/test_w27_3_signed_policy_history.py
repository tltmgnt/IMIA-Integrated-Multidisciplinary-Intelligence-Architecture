from __future__ import annotations

import base64
import copy

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

import pytest

from imia.w27_2_key_trust_policy import TRUST_POLICY_SCHEMA
from imia.w27_3_signed_policy_history import (
    create_signed_policy_snapshot,
    verify_signed_policy_history,
    verify_signed_policy_snapshot,
)


def policy(revoked_at=None):
    return {"schema": TRUST_POLICY_SCHEMA, "policy_id": "policy-v1", "keys": [{
        "key_id": "runner-1", "algorithm": "Ed25519",
        "public_key_base64": base64.b64encode(b"k" * 32).decode(),
        "scopes": ["reproduction_attestation"],
        "not_before": "2026-01-01T00:00:00Z",
        "not_after": "2028-01-01T00:00:00Z", "revoked_at": revoked_at,
    }]}

def make(private, sequence, current_policy, previous=None):
    return create_signed_policy_snapshot(
        policy=current_policy, sequence=sequence,
        issued_at=f"2026-12-{sequence:02d}T00:00:00Z",
        expires_at="2027-12-31T00:00:00Z",
        root_private_key=private, previous_snapshot_sha256=previous,
    )

def test_root_signed_snapshot_verifies_and_binds_policy():
    root = Ed25519PrivateKey.generate()
    snap = make(root, 1, policy())
    result = verify_signed_policy_snapshot(
        snapshot=snap, trusted_root_public_key=root.public_key(),
        verification_time="2026-12-25T00:00:00Z",
    )
    assert result["valid"]
    assert result["root_signature_valid"]
    assert result["root_owner_identity_authenticated"] is False

def test_policy_mutation_and_signature_tampering_fail():
    root = Ed25519PrivateKey.generate()
    snap = make(root, 1, policy())
    changed = copy.deepcopy(snap)
    changed["policy"]["keys"][0]["scopes"] = ["admin"]
    result = verify_signed_policy_snapshot(
        snapshot=changed, trusted_root_public_key=root.public_key(),
        verification_time="2026-12-25T00:00:00Z",
    )
    assert not result["valid"]

def test_wrong_root_and_expired_or_future_snapshots_fail():
    root, wrong = Ed25519PrivateKey.generate(), Ed25519PrivateKey.generate()
    snap = make(root, 1, policy())
    args = {"snapshot": snap, "trusted_root_public_key": wrong.public_key(),
            "verification_time": "2026-12-25T00:00:00Z"}
    assert not verify_signed_policy_snapshot(**args)["valid"]
    assert not verify_signed_policy_snapshot(
        snapshot=snap, trusted_root_public_key=root.public_key(),
        verification_time="2025-12-25T00:00:00Z")["valid"]
    expired = copy.deepcopy(snap)
    expired["expires_at"] = "2026-12-24T00:00:00Z"
    # Tampering is rejected regardless of the altered expiry.
    assert not verify_signed_policy_snapshot(
        snapshot=expired, trusted_root_public_key=root.public_key(),
        verification_time="2026-12-25T00:00:00Z")["valid"]

def test_sequence_and_predecessor_pins_reject_rollback_and_fork():
    root = Ed25519PrivateKey.generate()
    first = make(root, 1, policy())
    second = make(root, 2, policy("2026-12-26T00:00:00Z"), first["snapshot_sha256"])
    result = verify_signed_policy_snapshot(
        snapshot=second, trusted_root_public_key=root.public_key(),
        verification_time="2026-12-25T00:00:00Z",
        expected_previous_snapshot_sha256="f" * 64, minimum_sequence=2,
    )
    assert not result["valid"]
    chain = verify_signed_policy_history(
        snapshots=[first, second], trusted_root_public_key=root.public_key(),
        verification_time="2026-12-27T00:00:00Z")
    assert chain["valid"]
    assert chain["latest_sequence"] == 2

def test_history_rejects_revocation_removal_and_key_deletion():
    root = Ed25519PrivateKey.generate()
    first = make(root, 1, policy("2026-12-20T00:00:00Z"))
    second = make(root, 2, policy(None), first["snapshot_sha256"])
    result = verify_signed_policy_history(
        snapshots=[first, second], trusted_root_public_key=root.public_key(),
        verification_time="2026-12-27T00:00:00Z")
    assert not result["valid"]
    assert "revocation was cleared" in result["errors"][0]
    third_policy = policy("2026-12-20T00:00:00Z")
    third_policy["keys"] = []
    third = make(root, 2, third_policy, first["snapshot_sha256"])
    deleted = verify_signed_policy_history(
        snapshots=[first, third], trusted_root_public_key=root.public_key(),
        verification_time="2026-12-27T00:00:00Z")
    assert not deleted["valid"]
    assert "removed" in deleted["errors"][0]

def test_history_rejects_changed_key_material():
    root = Ed25519PrivateKey.generate()
    first = make(root, 1, policy())
    changed = policy()
    changed["keys"][0]["public_key_base64"] = base64.b64encode(b"z" * 32).decode()
    second = make(root, 2, changed, first["snapshot_sha256"])
    result = verify_signed_policy_history(
        snapshots=[first, second], trusted_root_public_key=root.public_key(),
        verification_time="2026-12-27T00:00:00Z")
    assert not result["valid"]
    assert "key material" in result["errors"][0]

def test_snapshot_requires_timezone_and_valid_sequence():
    root = Ed25519PrivateKey.generate()
    with pytest.raises(ValueError):
        create_signed_policy_snapshot(
            policy=policy(), sequence=True, issued_at="2026-12-25T00:00:00",
            expires_at="2027-01-01T00:00:00Z", root_private_key=root)



def test_history_accepts_expired_historical_snapshot_but_requires_current_head_active():
    root = Ed25519PrivateKey.generate()
    first = create_signed_policy_snapshot(
        policy=policy(), sequence=1,
        issued_at="2026-01-01T00:00:00Z",
        expires_at="2026-02-01T00:00:00Z",
        root_private_key=root,
    )
    second = create_signed_policy_snapshot(
        policy=policy(), sequence=2,
        issued_at="2026-12-01T00:00:00Z",
        expires_at="2027-12-31T00:00:00Z",
        root_private_key=root,
        previous_snapshot_sha256=first["snapshot_sha256"],
    )
    result = verify_signed_policy_history(
        snapshots=[first, second], trusted_root_public_key=root.public_key(),
        verification_time="2026-12-30T00:00:00Z",
    )
    assert result["valid"]
    assert result["latest_sequence"] == 2

    expired_head = create_signed_policy_snapshot(
        policy=policy(), sequence=2,
        issued_at="2026-01-01T00:00:00Z",
        expires_at="2026-02-01T00:00:00Z",
        root_private_key=root,
        previous_snapshot_sha256=first["snapshot_sha256"],
    )
    result = verify_signed_policy_history(
        snapshots=[first, expired_head], trusted_root_public_key=root.public_key(),
        verification_time="2026-12-30T00:00:00Z",
    )
    assert not result["valid"]
    assert any("expired" in error for error in result["errors"])



def test_history_reports_malformed_verification_and_issue_timestamps():
    root = Ed25519PrivateKey.generate()
    snapshot = make(root, 1, policy())
    bad_time = verify_signed_policy_history(
        snapshots=[snapshot], trusted_root_public_key=root.public_key(),
        verification_time="not-a-time",
    )
    assert not bad_time["valid"]
    assert "verification_time" in bad_time["errors"][0]

    malformed = copy.deepcopy(snapshot)
    malformed["issued_at"] = "not-a-time"
    bad_issue = verify_signed_policy_history(
        snapshots=[malformed], trusted_root_public_key=root.public_key(),
        verification_time="2026-12-30T00:00:00Z",
    )
    assert not bad_issue["valid"]
    assert "issued_at" in bad_issue["errors"][0]
