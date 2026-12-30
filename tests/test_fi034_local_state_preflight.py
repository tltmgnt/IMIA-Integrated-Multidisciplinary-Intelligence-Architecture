from __future__ import annotations

import pytest

from imia.approval_policy_anchor import (
    ApprovalPolicyAnchorError,
    accept_policy_with_monotonic_anchor,
)
from imia.approval_policy import create_signed_approval_policy_snapshot
from imia.approval_policy_file_anchor import SQLiteHostMonotonicAnchor
from imia.approval_policy_state import _root_fingerprint


Ed25519PrivateKey = pytest.importorskip(
    "cryptography.hazmat.primitives.asymmetric.ed25519"
).Ed25519PrivateKey


def _snapshot(root, *, sequence: int, previous: str | None):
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


def _accept(anchor, database, root, snapshot, *, sequence: int, digest: str | None):
    return accept_policy_with_monotonic_anchor(
        anchor=anchor,
        database=str(database),
        snapshot=snapshot,
        trusted_root_public_key=root.public_key(),
        verification_time="2026-12-30T00:00:00Z",
        expected_anchor_sequence=sequence,
        expected_anchor_sha256=digest,
    )


def test_rolled_back_local_state_is_rejected_before_real_anchor_advances(tmp_path):
    root = Ed25519PrivateKey.generate()
    anchor = SQLiteHostMonotonicAnchor(tmp_path / "external-anchor.sqlite3")
    current_state = tmp_path / "current-policy.sqlite3"
    first = _snapshot(root, sequence=1, previous=None)

    accepted = _accept(
        anchor, current_state, root, first, sequence=0, digest=None
    )
    assert accepted["accepted"] is True
    first_head = {
        "sequence": 1,
        "snapshot_sha256": first["snapshot_sha256"],
    }
    root_fingerprint = _root_fingerprint(root.public_key())
    assert anchor.read_head(root_fingerprint=root_fingerprint) == first_head

    # A distinct empty database models local state restored to genesis while
    # the separately persisted anchor remains at sequence one.
    rolled_back_state = tmp_path / "restored-policy.sqlite3"
    second = _snapshot(
        root, sequence=2, previous=first["snapshot_sha256"]
    )
    with pytest.raises(
        ApprovalPolicyAnchorError,
        match="local SQLite head is neither predecessor nor exact retry target",
    ):
        _accept(
            anchor,
            rolled_back_state,
            root,
            second,
            sequence=1,
            digest=first["snapshot_sha256"],
        )

    # Critical invariant: rejected local divergence must not mutate the anchor.
    assert anchor.read_head(root_fingerprint=root_fingerprint) == first_head
