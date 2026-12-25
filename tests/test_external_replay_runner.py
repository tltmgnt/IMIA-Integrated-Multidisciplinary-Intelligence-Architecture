from __future__ import annotations

import importlib.util
import json
import subprocess
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "run_external_replay.py"
SPEC = importlib.util.spec_from_file_location("external_replay", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def test_external_replay_manifest_has_six_full_commit_pins() -> None:
    manifest = MODULE.load_manifest(MODULE.DEFAULT_MANIFEST)
    campaigns = manifest["campaigns"]
    assert len(campaigns) == 6
    assert len({campaign["id"] for campaign in campaigns}) == 6
    assert all(len(campaign["commit"]) == 40 for campaign in campaigns)


def test_manifest_rejects_parent_directory_command_workdir(tmp_path: Path) -> None:
    manifest = {
        "schema": "imia.external-replay-manifest.v1",
        "campaigns": [{
            "id": "TEST",
            "commit": "a" * 40,
            "repository": "https://github.com/example/project.git",
            "commands": [{"name": "unsafe", "argv": ["true"], "cwd": "../outside"}],
        }],
    }
    path = tmp_path / "manifest.json"
    path.write_text(json.dumps(manifest), encoding="utf-8")
    try:
        MODULE.load_manifest(path)
    except ValueError as exc:
        assert "unsafe working directory" in str(exc)
    else:
        raise AssertionError("unsafe working directory was accepted")


def test_logged_command_records_exit_and_log_digests(tmp_path: Path) -> None:
    record = MODULE.logged(
        ["python3", "-c", "print('replay-smoke')"],
        tmp_path,
        tmp_path,
        "smoke",
        10,
    )
    assert record["status"] == "passed"
    assert record["exit_code"] == 0
    assert len(record["stdout_sha256"]) == 64
    assert len(record["stderr_sha256"]) == 64
    assert "replay-smoke" in (tmp_path / record["stdout_log"]).read_text(encoding="utf-8")


def test_logged_command_marks_missing_executable_unavailable(tmp_path: Path) -> None:
    record = MODULE.logged(
        ["imia-command-that-does-not-exist"],
        tmp_path,
        tmp_path,
        "missing",
        10,
    )
    assert record["status"] == "unavailable"
    assert record["exit_code"] is None
