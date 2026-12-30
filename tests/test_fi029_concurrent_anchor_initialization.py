from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

import pytest

from imia.approval_policy_anchor import ApprovalPolicyAnchorError
from imia.approval_policy_file_anchor import SQLiteHostMonotonicAnchor

_ROOT_A = "a" * 64
_ROOT_B = "b" * 64
_DIGEST_A = "1" * 64
_DIGEST_B = "2" * 64

_INIT_WORKER = r"""
import json
import sys
from imia.approval_policy_file_anchor import SQLiteHostMonotonicAnchor

anchor = SQLiteHostMonotonicAnchor(sys.argv[1])
print(json.dumps(anchor.read_head(root_fingerprint="a" * 64)))
"""


def test_simultaneous_first_use_initialization_is_safe_across_processes(tmp_path):
    database = tmp_path / "new-shared-anchor.sqlite3"
    barrier = tmp_path / "release"
    ready = [tmp_path / "ready-one", tmp_path / "ready-two"]
    worker = r"""
import json
import sys
import time
from pathlib import Path
from imia.approval_policy_file_anchor import SQLiteHostMonotonicAnchor

database, ready, release = sys.argv[1:]
Path(ready).touch()
deadline = time.monotonic() + 15
while not Path(release).exists():
    if time.monotonic() > deadline:
        raise SystemExit("timed out waiting for release")
    time.sleep(0.01)
anchor = SQLiteHostMonotonicAnchor(database)
print(json.dumps(anchor.read_head(root_fingerprint="a" * 64)))
"""
    processes = [
        subprocess.Popen(
            [sys.executable, "-c", worker, str(database), str(marker), str(barrier)],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        for marker in ready
    ]
    try:
        deadline = time.monotonic() + 15
        while not all(marker.exists() for marker in ready):
            if time.monotonic() > deadline:
                raise AssertionError("initializers did not reach the synchronized start")
            time.sleep(0.01)
        barrier.touch()
        outputs = []
        for process in processes:
            stdout, stderr = process.communicate(timeout=20)
            assert process.returncode == 0, stderr
            outputs.append(json.loads(stdout.strip()))
        assert outputs == [
            {"sequence": 0, "snapshot_sha256": None},
            {"sequence": 0, "snapshot_sha256": None},
        ]
    finally:
        barrier.touch()
        for process in processes:
            if process.poll() is None:
                process.kill()
                process.communicate(timeout=5)


def test_anchor_heads_are_isolated_by_root_fingerprint(tmp_path):
    anchor = SQLiteHostMonotonicAnchor(tmp_path / "roots.sqlite3")
    assert anchor.compare_and_swap(
        root_fingerprint=_ROOT_A,
        expected_sequence=0,
        expected_snapshot_sha256=None,
        new_sequence=1,
        new_snapshot_sha256=_DIGEST_A,
    )
    assert anchor.read_head(root_fingerprint=_ROOT_A) == {
        "sequence": 1, "snapshot_sha256": _DIGEST_A
    }
    assert anchor.read_head(root_fingerprint=_ROOT_B) == {
        "sequence": 0, "snapshot_sha256": None
    }
    assert anchor.compare_and_swap(
        root_fingerprint=_ROOT_B,
        expected_sequence=0,
        expected_snapshot_sha256=None,
        new_sequence=1,
        new_snapshot_sha256=_DIGEST_B,
    )


def test_incompatible_schema_marker_fails_closed(tmp_path):
    import sqlite3

    database = tmp_path / "incompatible.sqlite3"
    with sqlite3.connect(database) as connection:
        connection.execute(
            "CREATE TABLE anchor_metadata (key TEXT PRIMARY KEY, value TEXT NOT NULL)"
        )
        connection.execute(
            "INSERT INTO anchor_metadata(key, value) VALUES ('schema', 'foreign.schema.v9')"
        )
    with pytest.raises(ApprovalPolicyAnchorError, match="schema identifier is incompatible"):
        SQLiteHostMonotonicAnchor(database)


def test_malformed_persisted_head_fails_closed(tmp_path):
    import sqlite3

    database = tmp_path / "corrupt.sqlite3"
    anchor = SQLiteHostMonotonicAnchor(database)
    assert anchor.compare_and_swap(
        root_fingerprint=_ROOT_A,
        expected_sequence=0,
        expected_snapshot_sha256=None,
        new_sequence=1,
        new_snapshot_sha256=_DIGEST_A,
    )
    with sqlite3.connect(database) as connection:
        connection.execute(
            "UPDATE monotonic_heads SET snapshot_sha256 = ? WHERE root_fingerprint = ?",
            ("not-a-digest", _ROOT_A),
        )
    with pytest.raises(ApprovalPolicyAnchorError, match="stored host anchor head is malformed"):
        anchor.read_head(root_fingerprint=_ROOT_A)
