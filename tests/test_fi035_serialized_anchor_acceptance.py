from __future__ import annotations

import threading

import pytest

from imia import approval_policy_anchor as anchor_module
from imia.approval_policy import create_signed_approval_policy_snapshot
from imia.approval_policy_anchor import (
    ApprovalPolicyAnchorError,
    accept_policy_with_monotonic_anchor,
)
from imia.approval_policy_file_anchor import SQLiteHostMonotonicAnchor
from imia.approval_policy_state import _root_fingerprint

Ed25519PrivateKey = pytest.importorskip(
    "cryptography.hazmat.primitives.asymmetric.ed25519"
).Ed25519PrivateKey


class ObservedConnection:
    def __init__(self, connection, *, competing_writer, attempted, acquired):
        self._connection = connection
        self._competing_writer = competing_writer
        self._attempted = attempted
        self._acquired = acquired

    def execute(self, sql, *args, **kwargs):
        if self._competing_writer and sql.strip().upper() == "BEGIN IMMEDIATE":
            self._attempted.set()
            result = self._connection.execute(sql, *args, **kwargs)
            self._acquired.set()
            return result
        return self._connection.execute(sql, *args, **kwargs)

    def __getattr__(self, name):
        return getattr(self._connection, name)


class PausingAnchor:
    def __init__(self, inner):
        self.inner = inner
        self.cas_entered = threading.Event()
        self.release_cas = threading.Event()

    def read_head(self, *, root_fingerprint):
        return self.inner.read_head(root_fingerprint=root_fingerprint)

    def compare_and_swap(self, **kwargs):
        self.cas_entered.set()
        if not self.release_cas.wait(timeout=10):
            raise TimeoutError("test did not release first compare-and-swap")
        return self.inner.compare_and_swap(**kwargs)


def _snapshot(root, receipt_key_id: str):
    return create_signed_approval_policy_snapshot(
        policy_id="approval-policy-main",
        sequence=1,
        issued_at="2026-12-01T00:00:00Z",
        expires_at="2027-12-31T00:00:00Z",
        active_receipt_key_id=receipt_key_id,
        allowed_receipt_key_ids=[receipt_key_id],
        revoked_receipt_key_ids=[],
        root_private_key=root,
        previous_snapshot_sha256=None,
    )


def _accept(anchor, database, root, snapshot):
    return accept_policy_with_monotonic_anchor(
        anchor=anchor,
        database=str(database),
        snapshot=snapshot,
        trusted_root_public_key=root.public_key(),
        verification_time="2026-12-30T00:00:00Z",
        expected_anchor_sequence=0,
        expected_anchor_sha256=None,
    )


def test_concurrent_fork_is_rejected_without_advancing_anchor_again(tmp_path, monkeypatch):
    root = Ed25519PrivateKey.generate()
    database = tmp_path / "policy.sqlite3"
    real_anchor = SQLiteHostMonotonicAnchor(tmp_path / "external.sqlite3")
    anchor = PausingAnchor(real_anchor)
    first = _snapshot(root, "receipt-first")
    competing = _snapshot(root, "receipt-competing")
    results = {}
    second_begin_attempted = threading.Event()
    second_begin_acquired = threading.Event()
    real_connect = anchor_module._connect

    def observed_connect(path):
        competing_writer = threading.current_thread().name == "fi035-competing-writer"
        connection = real_connect(path)
        return ObservedConnection(
            connection,
            competing_writer=competing_writer,
            attempted=second_begin_attempted,
            acquired=second_begin_acquired,
        )

    monkeypatch.setattr(anchor_module, "_connect", observed_connect)

    def accept_first():
        results["first"] = _accept(anchor, database, root, first)

    def accept_competing():
        try:
            results["second"] = _accept(anchor, database, root, competing)
        except ApprovalPolicyAnchorError as exc:
            results["second_error"] = exc

    first_thread = threading.Thread(target=accept_first, name="fi035-first-writer")
    second_thread = threading.Thread(target=accept_competing, name="fi035-competing-writer")
    first_thread.start()
    assert anchor.cas_entered.wait(timeout=10)
    second_thread.start()
    assert second_begin_attempted.wait(timeout=10)
    # Observe the competing thread immediately before its real SQLite
    # BEGIN IMMEDIATE call. While the first writer is paused inside external
    # CAS and retains its write reservation, the second BEGIN must not return.
    assert not second_begin_acquired.wait(timeout=0.2)
    assert second_thread.is_alive()
    assert "second" not in results
    anchor.release_cas.set()
    first_thread.join(timeout=15)
    second_thread.join(timeout=15)

    assert not first_thread.is_alive()
    assert not second_thread.is_alive()
    assert results["first"]["accepted"] is True
    assert isinstance(results.get("second_error"), ApprovalPolicyAnchorError)
    expected = {
        "sequence": 1,
        "snapshot_sha256": first["snapshot_sha256"],
    }
    fingerprint = _root_fingerprint(root.public_key())
    assert real_anchor.read_head(root_fingerprint=fingerprint) == expected
