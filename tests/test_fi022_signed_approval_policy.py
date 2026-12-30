from __future__ import annotations

import copy

import pytest

pytest.importorskip("cryptography")
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from imia.approval_policy import (
    ApprovalPolicyError, create_signed_approval_policy_snapshot,
    verify_signed_approval_policy_snapshot,
)
from imia.durable_approval_guard import DurableApprovalConsumptionGuard

def make(root, *, sequence=1, previous=None, active="receipt-new",
         allowed=None, revoked=None, expires="2027-12-31T00:00:00Z"):
    return create_signed_approval_policy_snapshot(
        policy_id="approval-policy-main", sequence=sequence,
        issued_at="2026-12-01T00:00:00Z", expires_at=expires,
        active_receipt_key_id=active,
        allowed_receipt_key_ids=allowed or [active, "receipt-old"],
        revoked_receipt_key_ids=revoked or [],
        root_private_key=root, previous_snapshot_sha256=previous,
    )

def verify(root, snapshot, *, sequence=1, previous=None):
    return verify_signed_approval_policy_snapshot(
        snapshot=snapshot, trusted_root_public_key=root.public_key(),
        verification_time="2026-12-30T00:00:00Z",
        minimum_sequence=sequence, expected_previous_snapshot_sha256=previous,
    )

def test_signed_policy_binds_allowlist_revocations_and_active_key():
    root = Ed25519PrivateKey.generate()
    snapshot = make(root, allowed=["receipt-new"], revoked=["receipt-old"])
    # active key must be in allowlist and cannot be revoked
    # This fixture is intentionally invalid: revoked key cannot also be allowed.
    with pytest.raises(ApprovalPolicyError):
        verify(root, snapshot)

def test_valid_signed_policy_verifies_exact_pinned_successor():
    root = Ed25519PrivateKey.generate()
    snapshot = make(root, allowed=["receipt-new"], revoked=["receipt-old"])
    # Construct an internally consistent snapshot with a retired key removed from allowlist.
    snapshot = make(root, allowed=["receipt-new"], revoked=["receipt-retired"])
    verified = verify(root, snapshot)
    assert verified.sequence == 1
    assert verified.active_receipt_key_id == "receipt-new"
    assert verified.revoked_receipt_key_ids == frozenset({"receipt-retired"})

def test_policy_tampering_wrong_root_expiry_and_wrong_pin_fail():
    root, other = Ed25519PrivateKey.generate(), Ed25519PrivateKey.generate()
    snapshot = make(root)
    changed = copy.deepcopy(snapshot)
    changed["revoked_receipt_key_ids"] = ["receipt-old"]
    with pytest.raises(ApprovalPolicyError):
        verify(root, changed)
    with pytest.raises(ApprovalPolicyError):
        verify(other, snapshot)
    with pytest.raises(ApprovalPolicyError):
        verify(root, snapshot, sequence=2)
    with pytest.raises(ApprovalPolicyError):
        verify_signed_approval_policy_snapshot(
            snapshot=snapshot, trusted_root_public_key=root.public_key(),
            verification_time="2028-01-01T00:00:00Z",
            minimum_sequence=1, expected_previous_snapshot_sha256=None,
        )

def test_guard_accepts_only_keyring_consistent_with_verified_policy(tmp_path):
    root = Ed25519PrivateKey.generate()
    snapshot = make(root, allowed=["receipt-new"], revoked=["receipt-old"])
    policy = verify(root, snapshot)
    guard = DurableApprovalConsumptionGuard(
        tmp_path / "approvals.sqlite3",
        receipt_signing_key=b"new approval signing key material 32 bytes",
        receipt_key_id="receipt-new",
        receipt_policy=policy,
    )
    assert guard.verify_lookup("not-present", required_policy_version=1).status == "NOT_PRESENT"
    with pytest.raises(ValueError, match="not authorized"):
        DurableApprovalConsumptionGuard(
            tmp_path / "other.sqlite3",
            receipt_signing_key=b"another approval signing key material 32",
            receipt_key_id="unlisted-key",
            receipt_policy=policy,
        )

def test_non_genesis_policy_requires_exact_predecessor_pin():
    root = Ed25519PrivateKey.generate()
    first = make(root)
    second = make(root, sequence=2, previous=first["snapshot_sha256"])
    verified = verify(root, second, sequence=2, previous=first["snapshot_sha256"])
    assert verified.sequence == 2
    with pytest.raises(ApprovalPolicyError):
        verify(root, second, sequence=2, previous="f" * 64)
