from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

from imia.approval_policy_file_anchor import SQLiteHostMonotonicAnchor

_ROOT = "e" * 64
_FIRST = "1" * 64
_SECOND = "2" * 64

_UNCOMMITTED_WRITER = r"""
import sqlite3
import sys
import time
from pathlib import Path

database, root, digest, ready = sys.argv[1:]
connection = sqlite3.connect(database, isolation_level=None)
connection.execute("PRAGMA synchronous = FULL")
connection.execute("BEGIN IMMEDIATE")
connection.execute(
    "UPDATE monotonic_heads SET sequence = 2, snapshot_sha256 = ? "
    "WHERE root_fingerprint = ?",
    (digest, root),
)
Path(ready).touch()
while True:
    time.sleep(1)
"""

_COMMITTED_WRITER = r"""
import os
import sys
from pathlib import Path
from imia.approval_policy_file_anchor import SQLiteHostMonotonicAnchor

database, root, digest, ready = sys.argv[1:]
anchor = SQLiteHostMonotonicAnchor(database)
won = anchor.compare_and_swap(
    root_fingerprint=root,
    expected_sequence=0,
    expected_snapshot_sha256=None,
    new_sequence=1,
    new_snapshot_sha256=digest,
)
if not won:
    raise SystemExit("expected first CAS to win")
Path(ready).touch()
os._exit(0)
"""


def _seed(database: Path) -> SQLiteHostMonotonicAnchor:
    anchor = SQLiteHostMonotonicAnchor(database)
    assert anchor.compare_and_swap(
        root_fingerprint=_ROOT,
        expected_sequence=0,
        expected_snapshot_sha256=None,
        new_sequence=1,
        new_snapshot_sha256=_FIRST,
    )
    return anchor


def test_killed_uncommitted_writer_recovers_previous_anchor_head(tmp_path: Path):
    database = tmp_path / "crash-before-commit.sqlite3"
    anchor = _seed(database)
    ready = tmp_path / "transaction-open"
    process = subprocess.Popen(
        [sys.executable, "-c", _UNCOMMITTED_WRITER, str(database), _ROOT, _SECOND, str(ready)]
    )
    try:
        deadline = time.monotonic() + 15
        while not ready.exists():
            if process.poll() is not None:
                raise AssertionError("writer exited before opening its transaction")
            if time.monotonic() >= deadline:
                raise AssertionError("writer did not reach the uncommitted update")
            time.sleep(0.01)
        process.kill()
        process.wait(timeout=10)
    finally:
        if process.poll() is None:
            process.kill()
            process.wait(timeout=5)

    reopened = SQLiteHostMonotonicAnchor(database)
    assert reopened.read_head(root_fingerprint=_ROOT) == {
        "sequence": 1,
        "snapshot_sha256": _FIRST,
    }
    assert anchor.read_head(root_fingerprint=_ROOT) == {
        "sequence": 1,
        "snapshot_sha256": _FIRST,
    }


def test_committed_head_survives_immediate_worker_exit(tmp_path: Path):
    database = tmp_path / "crash-after-commit.sqlite3"
    ready = tmp_path / "committed"
    process = subprocess.Popen(
        [sys.executable, "-c", _COMMITTED_WRITER, str(database), _ROOT, _FIRST, str(ready)]
    )
    try:
        deadline = time.monotonic() + 15
        while not ready.exists():
            if process.poll() is not None:
                raise AssertionError("worker exited before reporting committed CAS")
            if time.monotonic() >= deadline:
                raise AssertionError("worker did not report committed CAS")
            time.sleep(0.01)
        assert process.wait(timeout=10) == 0
    finally:
        if process.poll() is None:
            process.kill()
            process.wait(timeout=5)

    reopened = SQLiteHostMonotonicAnchor(database)
    assert reopened.read_head(root_fingerprint=_ROOT) == {
        "sequence": 1,
        "snapshot_sha256": _FIRST,
    }
