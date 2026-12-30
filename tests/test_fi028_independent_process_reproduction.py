from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = "c" * 64
FIRST = "1" * 64
SECOND = "2" * 64

_WORKER = r"""
import json
import sys
import time
from pathlib import Path
from imia.approval_policy_file_anchor import SQLiteHostMonotonicAnchor

database, root, digest, ready_path, release_path = sys.argv[1:]
Path(ready_path).touch()
deadline = time.monotonic() + 15
while not Path(release_path).exists():
    if time.monotonic() >= deadline:
        raise SystemExit("timed out waiting for concurrent process release")
    time.sleep(0.01)

anchor = SQLiteHostMonotonicAnchor(database)
won = anchor.compare_and_swap(
    root_fingerprint=root,
    expected_sequence=0,
    expected_snapshot_sha256=None,
    new_sequence=1,
    new_snapshot_sha256=digest,
)
print(json.dumps({"won": won, "head": dict(anchor.read_head(root_fingerprint=root))}))
"""

_RESTART_WORKER = r"""
import json
import sys
from imia.approval_policy_file_anchor import SQLiteHostMonotonicAnchor

database, root, digest = sys.argv[1:]
anchor = SQLiteHostMonotonicAnchor(database)
won = anchor.compare_and_swap(
    root_fingerprint=root,
    expected_sequence=0,
    expected_snapshot_sha256=None,
    new_sequence=1,
    new_snapshot_sha256=digest,
)
print(json.dumps({"won": won, "head": dict(anchor.read_head(root_fingerprint=root))}))
"""


def _run_worker(database: Path, digest: str) -> dict[str, object]:
    env = os.environ.copy()
    result = subprocess.run(
        [sys.executable, "-c", _RESTART_WORKER, str(database), ROOT, digest],
        check=True,
        capture_output=True,
        text=True,
        timeout=15,
        env=env,
    )
    return json.loads(result.stdout.strip())


def test_independent_processes_racing_same_anchor_have_one_winner(tmp_path):
    database = tmp_path / "shared-anchor.sqlite3"
    from imia.approval_policy_file_anchor import SQLiteHostMonotonicAnchor

    SQLiteHostMonotonicAnchor(database)
    release = tmp_path / "release-workers"
    ready_paths = [tmp_path / "first-ready", tmp_path / "second-ready"]
    workers = [
        subprocess.Popen(
            [
                sys.executable,
                "-c",
                _WORKER,
                str(database),
                ROOT,
                digest,
                str(ready),
                str(release),
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        for digest, ready in zip((FIRST, SECOND), ready_paths, strict=True)
    ]

    try:
        deadline = time.monotonic() + 15
        while not all(path.exists() for path in ready_paths):
            if time.monotonic() >= deadline:
                raise AssertionError("workers did not reach the synchronized start")
            time.sleep(0.01)
        release.touch()

        outputs = []
        for process in workers:
            stdout, stderr = process.communicate(timeout=20)
            assert process.returncode == 0, stderr
            outputs.append(json.loads(stdout.strip()))
    finally:
        release.touch()
        for process in workers:
            if process.poll() is None:
                process.kill()
                process.communicate(timeout=5)

    assert sum(bool(item["won"]) for item in outputs) == 1
    heads = [item["head"] for item in outputs]
    assert all(head["sequence"] == 1 for head in heads)
    assert heads[0] == heads[1]
    assert heads[0]["snapshot_sha256"] in {FIRST, SECOND}


def test_fresh_process_reproduces_persisted_head(tmp_path):
    database = tmp_path / "restart-anchor.sqlite3"
    from imia.approval_policy_file_anchor import SQLiteHostMonotonicAnchor

    anchor = SQLiteHostMonotonicAnchor(database)
    assert anchor.compare_and_swap(
        root_fingerprint=ROOT,
        expected_sequence=0,
        expected_snapshot_sha256=None,
        new_sequence=1,
        new_snapshot_sha256=FIRST,
    )
    observed = _run_worker(database, SECOND)
    assert observed["won"] is False
    assert observed["head"] == {"sequence": 1, "snapshot_sha256": FIRST}
