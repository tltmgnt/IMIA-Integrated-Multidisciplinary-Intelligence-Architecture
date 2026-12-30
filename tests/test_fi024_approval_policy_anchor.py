from __future__ import annotations

import copy

import pytest

from imia.approval_policy import ApprovalPolicyError, create_signed_approval_policy_snapshot
from imia.approval_policy_anchor import (
    ApprovalPolicyAnchorError,
    accept_policy_with_monotonic_anchor,
)
from imia.approval_policy_state import _root_fingerprint

Ed25519PrivateKey = pytest.importorskip(
    "cryptography.hazmat.primitives.asymmetric.ed25519"
).Ed25519PrivateKey


class FakeMonotonicAnchor:
    """Test double only; not a production anti-rollback implementation."""

    def __init__(self):
        self.heads = {}

    def read_head(self, *, root_fingerprint):
        return self.heads.get(
            root_fingerprint, {"sequence": 0, "snapshot_sha256": None}
        )

    def compare_and_swap(
        self, *, root_fingerprint, expected_sequence,
        expected_snapshot_sha256, new_sequence, new_snapshot_sha256,
    ):
        current = self.read_head(root_fingerprint=root_fingerprint)
        if (current["sequence"], current["snapshot_sha256"]) != (
            expected_sequence, expected_snapshot_sha256
        ):
            return False
        if new_sequence != expected_sequence + 1:
            return False
        self.heads[root_fingerprint] = {
            "sequence": new_sequence,
            "snapshot_sha256": new_snapshot_sha256,
        }
        return True


def make_snapshot(root, *, sequence=1, previous=None):
    return create_signed_approval_policy_snapshot(
        policy_id="approval-policy-main",
        sequence=sequence,
        issued_at="2026-12-01T00:00:00Z",
        expires_at="2027-12-31T00:00:00Z",
        active_receipt_key_id="receipt-active",
        allowed_receipt_key_ids=["receipt-active"],
        revoked_receipt_key_ids=[],
        root_private_key=root,
        previous_snapshot_sha256=previous,
    )


def accept(anchor, database, root, snapshot, *, sequence=0, digest=None):
    return accept_policy_with_monotonic_anchor(
        anchor=anchor,
        database=str(database),
        snapshot=snapshot,
        trusted_root_public_key=root.public_key(),
        verification_time="2026-12-30T00:00:00Z",
        expected_anchor_sequence=sequence,
        expected_anchor_sha256=digest,
    )


def test_anchor_and_local_head_advance_together_on_success(tmp_path):
    root = Ed25519PrivateKey.generate()
    anchor = FakeMonotonicAnchor()
    snapshot = make_snapshot(root)
    result = accept(anchor, tmp_path / "state.sqlite3", root, snapshot)
    assert result["accepted"] is True
    assert result["external_anchor_advanced_or_confirmed"] is True
    assert result["production_anchor_attested"] is False
    assert result["anchor_head"]["snapshot_sha256"] == snapshot["snapshot_sha256"]


def test_retry_recovers_crash_after_anchor_cas_before_local_commit(
    tmp_path, monkeypatch
):
    import imia.approval_policy_anchor as subject

    root = Ed25519PrivateKey.generate()
    anchor = FakeMonotonicAnchor()
    database = tmp_path / "state.sqlite3"
    snapshot = make_snapshot(root)
    original = subject.accept_signed_approval_policy_snapshot
    calls = {"count": 0}

    def fail_once(**kwargs):
        calls["count"] += 1
        if calls["count"] == 1:
            raise OSError("simulated process interruption before local commit")
        return original(**kwargs)

    monkeypatch.setattr(subject, "accept_signed_approval_policy_snapshot", fail_once)
    with pytest.raises(ApprovalPolicyAnchorError, match="local commit failed"):
        accept(anchor, database, root, snapshot)
    result = accept(anchor, database, root, snapshot)
    assert result["accepted"] is True
    assert result["local_state"]["accepted"] is True
    assert calls["count"] == 2


def test_divergent_anchor_and_wrong_snapshot_fail_closed(tmp_path):
    root = Ed25519PrivateKey.generate()
    anchor = FakeMonotonicAnchor()
    database = tmp_path / "state.sqlite3"
    first = make_snapshot(root)
    accept(anchor, database, root, first)
    fork = make_snapshot(root, sequence=2, previous="a" * 64)
    with pytest.raises(ApprovalPolicyError, match="predecessor"):
        accept(
            anchor, database, root, fork,
            sequence=1, digest=first["snapshot_sha256"],
        )
    anchor.heads[_root_fingerprint(root.public_key())] = {
        "sequence": 1, "snapshot_sha256": "f" * 64
    }
    with pytest.raises(ApprovalPolicyAnchorError, match="external anchor"):
        accept(
            anchor, database, root,
            make_snapshot(root, sequence=2, previous=first["snapshot_sha256"]),
            sequence=1, digest=first["snapshot_sha256"],
        )


def test_compare_and_swap_race_is_accepted_only_if_exact_target_won(tmp_path):
    root = Ed25519PrivateKey.generate()
    anchor = FakeMonotonicAnchor()
    database = tmp_path / "state.sqlite3"
    snapshot = make_snapshot(root)
    original = anchor.compare_and_swap

    def competing_same_target(**kwargs):
        original(**kwargs)
        return False

    anchor.compare_and_swap = competing_same_target
    result = accept(anchor, database, root, snapshot)
    assert result["accepted"] is True

    anchor2 = FakeMonotonicAnchor()

    def competing_different_head(**kwargs):
        anchor2.heads[kwargs["root_fingerprint"]] = {
            "sequence": 1,
            "snapshot_sha256": "f" * 64,
        }
        return False

    anchor2.compare_and_swap = competing_different_head
    with pytest.raises(ApprovalPolicyAnchorError, match="lost a race"):
        accept(anchor2, tmp_path / "state2.sqlite3", root, snapshot)


def test_snapshot_tampering_never_advances_external_anchor(tmp_path):
    root = Ed25519PrivateKey.generate()
    anchor = FakeMonotonicAnchor()
    snapshot = make_snapshot(root)
    tampered = copy.deepcopy(snapshot)
    tampered["active_receipt_key_id"] = "attacker-key"
    with pytest.raises(ApprovalPolicyError):
        accept(anchor, tmp_path / "state.sqlite3", root, tampered)
    assert anchor.heads == {}
