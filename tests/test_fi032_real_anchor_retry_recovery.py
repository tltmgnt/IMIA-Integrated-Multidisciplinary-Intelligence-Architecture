from __future__ import annotations

import pytest

from imia.approval_policy import create_signed_approval_policy_snapshot
from imia.approval_policy_anchor import (
    ApprovalPolicyAnchorError,
    accept_policy_with_monotonic_anchor,
)
from imia.approval_policy_file_anchor import SQLiteHostMonotonicAnchor
from imia.approval_policy_state import _root_fingerprint, read_approval_policy_head

Ed25519PrivateKey = pytest.importorskip(
    "cryptography.hazmat.primitives.asymmetric.ed25519"
).Ed25519PrivateKey


def test_real_sqlite_anchor_recovers_exact_retry_after_local_commit_interruption(
    tmp_path, monkeypatch
):
    import imia.approval_policy_anchor as subject

    root = Ed25519PrivateKey.generate()
    database = str(tmp_path / "policy-state.sqlite3")
    anchor = SQLiteHostMonotonicAnchor(tmp_path / "separate-anchor.sqlite3")
    snapshot = create_signed_approval_policy_snapshot(
        policy_id="approval-policy-main",
        sequence=1,
        issued_at="2026-12-01T00:00:00Z",
        expires_at="2027-12-31T00:00:00Z",
        active_receipt_key_id="receipt-active",
        allowed_receipt_key_ids=["receipt-active"],
        revoked_receipt_key_ids=[],
        root_private_key=root,
        previous_snapshot_sha256=None,
    )
    original = subject.accept_signed_approval_policy_snapshot
    calls = 0

    def interrupt_once(**kwargs):
        nonlocal calls
        calls += 1
        if calls == 1:
            raise OSError("simulated interruption after external CAS")
        return original(**kwargs)

    monkeypatch.setattr(subject, "accept_signed_approval_policy_snapshot", interrupt_once)

    def accept():
        return accept_policy_with_monotonic_anchor(
            anchor=anchor,
            database=database,
            snapshot=snapshot,
            trusted_root_public_key=root.public_key(),
            verification_time="2026-12-30T00:00:00Z",
            expected_anchor_sequence=0,
            expected_anchor_sha256=None,
        )

    root_fingerprint = _root_fingerprint(root.public_key())
    with pytest.raises(ApprovalPolicyAnchorError, match="local commit failed"):
        accept()

    target = {
        "sequence": 1,
        "snapshot_sha256": snapshot["snapshot_sha256"],
    }
    assert anchor.read_head(root_fingerprint=root_fingerprint) == target
    assert read_approval_policy_head(
        database=database, trusted_root_public_key=root.public_key()
    ) == {"sequence": 0, "snapshot_sha256": None, "updated_at": None}

    result = accept()
    assert result["accepted"] is True
    assert result["local_state"]["accepted"] is True
    assert result["anchor_head"] == target
    assert anchor.read_head(root_fingerprint=root_fingerprint) == target
    assert read_approval_policy_head(
        database=database, trusted_root_public_key=root.public_key()
    ) == {**target, "updated_at": "2026-12-30T00:00:00Z"}
    assert calls == 2
