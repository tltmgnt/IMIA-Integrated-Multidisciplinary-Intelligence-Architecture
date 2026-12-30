from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

from imia.approval_policy_file_anchor import SQLiteHostMonotonicAnchor

_ROOT = "d" * 64
_WORKER = r"""
import json
import sys
import time
from pathlib import Path
from imia.approval_policy_file_anchor import SQLiteHostMonotonicAnchor

database, root, digest, ready, release = sys.argv[1:]
Path(ready).touch()
deadline = time.monotonic() + 20
while not Path(release).exists():
    if time.monotonic() >= deadline:
        raise SystemExit("timed out waiting for n-way CAS release")
    time.sleep(0.005)
anchor = SQLiteHostMonotonicAnchor(database)
won = anchor.compare_and_swap(
    root_fingerprint=root,
    expected_sequence=0,
    expected_snapshot_sha256=None,
    new_sequence=1,
    new_snapshot_sha256=digest,
)
print(json.dumps({"worker": digest, "won": won,
                  "head": dict(anchor.read_head(root_fingerprint=root))}))
"""


def test_eight_independent_processes_contending_for_one_head_have_one_winner(
    tmp_path: Path,
):
    database = tmp_path / "n-way-contention.sqlite3"
    SQLiteHostMonotonicAnchor(database)
    release = tmp_path / "release-all"
    worker_count = 8
    digests = [format(index, "064x") for index in range(1, worker_count + 1)]
    ready_paths = [tmp_path / f"ready-{index}" for index in range(worker_count)]
    processes = [
        subprocess.Popen(
            [
                sys.executable,
                "-c",
                _WORKER,
                str(database),
                _ROOT,
                digest,
                str(ready),
                str(release),
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        for digest, ready in zip(digests, ready_paths, strict=True)
    ]

    try:
        deadline = time.monotonic() + 20
        while not all(path.exists() for path in ready_paths):
            if time.monotonic() >= deadline:
                raise AssertionError("all workers did not reach synchronized start")
            time.sleep(0.01)
        release.touch()
        results = []
        for process in processes:
            stdout, stderr = process.communicate(timeout=30)
            assert process.returncode == 0, stderr
            results.append(json.loads(stdout.strip()))
    finally:
        release.touch()
        for process in processes:
            if process.poll() is None:
                process.kill()
                process.communicate(timeout=5)

    winners = [result for result in results if result["won"]]
    assert len(winners) == 1
    assert len(results) == worker_count
    observed_heads = [result["head"] for result in results]
    assert all(head == observed_heads[0] for head in observed_heads)
    assert observed_heads[0]["sequence"] == 1
    assert observed_heads[0]["snapshot_sha256"] in digests
    assert winners[0]["worker"] == observed_heads[0]["snapshot_sha256"]


def test_n_way_contention_does_not_advance_head_more_than_once(tmp_path: Path):
    database = tmp_path / "single-advance.sqlite3"
    anchor = SQLiteHostMonotonicAnchor(database)
    for sequence in range(1, 5):
        previous = anchor.read_head(root_fingerprint=_ROOT)
        assert anchor.compare_and_swap(
            root_fingerprint=_ROOT,
            expected_sequence=previous["sequence"],
            expected_snapshot_sha256=previous["snapshot_sha256"],
            new_sequence=sequence,
            new_snapshot_sha256=format(sequence, "064x"),
        )
    assert anchor.read_head(root_fingerprint=_ROOT) == {
        "sequence": 4,
        "snapshot_sha256": format(4, "064x"),
    }
