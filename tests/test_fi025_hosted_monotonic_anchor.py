from __future__ import annotations

import threading

import pytest

from imia.approval_policy_anchor import ApprovalPolicyAnchorError
from imia.approval_policy_file_anchor import SQLiteHostMonotonicAnchor

ROOT = "a" * 64
DIGEST_1 = "1" * 64
DIGEST_2 = "2" * 64


def test_anchor_persists_across_adapter_restart(tmp_path):
    path = tmp_path / "host-anchor.sqlite3"
    first = SQLiteHostMonotonicAnchor(path)
    assert first.read_head(root_fingerprint=ROOT) == {
        "sequence": 0, "snapshot_sha256": None
    }
    assert first.compare_and_swap(
        root_fingerprint=ROOT,
        expected_sequence=0,
        expected_snapshot_sha256=None,
        new_sequence=1,
        new_snapshot_sha256=DIGEST_1,
    )
    restarted = SQLiteHostMonotonicAnchor(path)
    assert restarted.read_head(root_fingerprint=ROOT) == {
        "sequence": 1, "snapshot_sha256": DIGEST_1
    }


def test_stale_predecessor_and_rollback_are_rejected(tmp_path):
    anchor = SQLiteHostMonotonicAnchor(tmp_path / "anchor.sqlite3")
    assert anchor.compare_and_swap(
        root_fingerprint=ROOT, expected_sequence=0,
        expected_snapshot_sha256=None, new_sequence=1,
        new_snapshot_sha256=DIGEST_1,
    )
    assert not anchor.compare_and_swap(
        root_fingerprint=ROOT, expected_sequence=0,
        expected_snapshot_sha256=None, new_sequence=1,
        new_snapshot_sha256=DIGEST_2,
    )
    with pytest.raises(ApprovalPolicyAnchorError, match="exactly one"):
        anchor.compare_and_swap(
            root_fingerprint=ROOT, expected_sequence=1,
            expected_snapshot_sha256=DIGEST_1, new_sequence=0,
            new_snapshot_sha256=DIGEST_2,
        )


def test_concurrent_compare_and_swap_has_single_winner(tmp_path):
    path = tmp_path / "anchor.sqlite3"
    anchors = [SQLiteHostMonotonicAnchor(path) for _ in range(2)]
    barrier = threading.Barrier(2)
    results = []

    def advance(anchor, digest):
        barrier.wait()
        results.append(anchor.compare_and_swap(
            root_fingerprint=ROOT, expected_sequence=0,
            expected_snapshot_sha256=None, new_sequence=1,
            new_snapshot_sha256=digest,
        ))

    threads = [
        threading.Thread(target=advance, args=(anchors[0], DIGEST_1)),
        threading.Thread(target=advance, args=(anchors[1], DIGEST_2)),
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=10)
    assert all(not thread.is_alive() for thread in threads)
    assert sorted(results) == [False, True]
    assert anchors[0].read_head(root_fingerprint=ROOT)["sequence"] == 1


def test_invalid_root_and_malformed_heads_fail_closed(tmp_path):
    anchor = SQLiteHostMonotonicAnchor(tmp_path / "anchor.sqlite3")
    with pytest.raises(ApprovalPolicyAnchorError, match="root_fingerprint"):
        anchor.read_head(root_fingerprint="not-a-fingerprint")
    with pytest.raises(ApprovalPolicyAnchorError, match="invalid compare-and-swap"):
        anchor.compare_and_swap(
            root_fingerprint=ROOT, expected_sequence=0,
            expected_snapshot_sha256="f" * 64, new_sequence=1,
            new_snapshot_sha256=DIGEST_1,
        )


def test_database_file_is_owner_only_where_supported(tmp_path):
    path = tmp_path / "anchor.sqlite3"
    SQLiteHostMonotonicAnchor(path)
    if path.stat().st_mode & 0o777:
        assert path.stat().st_mode & 0o077 == 0


def test_symlink_database_path_is_rejected(tmp_path):
    target = tmp_path / "target.sqlite3"
    target.touch()
    link = tmp_path / "anchor.sqlite3"
    link.symlink_to(target)
    with pytest.raises(ApprovalPolicyAnchorError, match="symlink"):
        SQLiteHostMonotonicAnchor(link)
