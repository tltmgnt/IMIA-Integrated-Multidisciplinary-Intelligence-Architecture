from pathlib import Path
from types import SimpleNamespace

import pytest

from imia.w26_16_reproduction_runner import (
    ReproductionRunnerError,
    run_verified_reproduction,
)


@pytest.fixture
def context(tmp_path, monkeypatch):
    root = tmp_path / "workspace"
    root.mkdir()
    cwd = root / "run"
    cwd.mkdir()
    executable = Path("/usr/bin/python3")
    if not executable.exists():
        executable = Path("/usr/local/bin/python3")
    if not executable.exists():
        pytest.skip("no known absolute Python executable for allowlist test")
    package = {
        "command": [str(executable), "-c", "print('ok')"],
        "working_directory": str(cwd),
        "package_sha256": "a" * 64,
        "evaluation_sha256": "b" * 64,
    }
    monkeypatch.setattr(
        "imia.w26_16_reproduction_runner.verify_reproduction_package",
        lambda **kwargs: {"valid": True, "errors": []},
    )
    return root, cwd, executable, package


def call_runner(context, **overrides):
    root, cwd, executable, package = context
    args = {
        "package": package,
        "report": {},
        "manifest": {},
        "artifact_bytes": {},
        "workspace_root": str(root),
        "allowed_executables": [str(executable)],
        "reproducer_id": "runner-1",
        "reproducer_affiliation": "Test Lab",
        "machine_description": "Local test runner",
    }
    args.update(overrides)
    return run_verified_reproduction(**args)


def test_runs_allowlisted_argv_without_shell_and_captures_outputs(context, monkeypatch):
    root, cwd, executable, package = context
    (cwd / "result.bin").write_bytes(b"result")
    observed = {}

    def fake_run(argv, **kwargs):
        observed["argv"] = argv
        observed["kwargs"] = kwargs
        return SimpleNamespace(returncode=0, stdout=b"done", stderr=b"")

    monkeypatch.setattr("imia.w26_16_reproduction_runner.subprocess.run", fake_run)
    result = call_runner(context, output_paths=["result.bin"])
    assert result["evidence"]["outcome"] == "completed_unassessed"
    assert result["stdout_bytes"] == b"done"
    assert result["output_artifacts"] == {"result.bin": b"result"}
    assert observed["kwargs"]["shell"] is False
    assert observed["kwargs"]["stdin"] is not None
    assert observed["argv"][0] == str(executable.resolve())


def test_rejects_non_allowlisted_executable(context):
    with pytest.raises(ReproductionRunnerError, match="not explicitly allowlisted"):
        call_runner(context, allowed_executables=[])


def test_rejects_workspace_escape(context, tmp_path):
    root, cwd, executable, package = context
    package["working_directory"] = str(tmp_path)
    with pytest.raises(ReproductionRunnerError, match="inside workspace_root"):
        call_runner(context)


def test_rejects_output_path_escape(context):
    with pytest.raises(ReproductionRunnerError, match="inside workspace_root"):
        call_runner(context, output_paths=["../../outside.bin"])


def test_timeout_is_preserved_as_failed_execution(context, monkeypatch):
    import subprocess

    def fake_run(argv, **kwargs):
        raise subprocess.TimeoutExpired(argv, kwargs["timeout"], output=b"partial", stderr=b"late")

    monkeypatch.setattr("imia.w26_16_reproduction_runner.subprocess.run", fake_run)
    result = call_runner(context, timeout_seconds=1)
    assert result["timed_out"] is True
    assert result["evidence"]["outcome"] == "process_failed"
    assert result["evidence"]["exit_code"] == 124
    assert result["stdout_bytes"] == b"partial"


def test_requires_positive_timeout_and_verified_package(context, monkeypatch):
    with pytest.raises(ReproductionRunnerError, match="positive"):
        call_runner(context, timeout_seconds=0)

    monkeypatch.setattr(
        "imia.w26_16_reproduction_runner.verify_reproduction_package",
        lambda **kwargs: {"valid": False, "errors": ["bad package"]},
    )
    with pytest.raises(ReproductionRunnerError, match="bad package"):
        call_runner(context)



def test_allowlist_and_invocation_use_canonical_executable_path(context, tmp_path):
    root, cwd, executable, package = context
    alias = tmp_path / "python-alias"
    alias.symlink_to(executable)
    package["command"][0] = str(alias)
    result = call_runner(
        context,
        allowed_executables=[str(alias)],
    )
    assert result["evidence"]["outcome"] == "completed_unassessed"


@pytest.mark.parametrize("timeout", [float("nan"), float("inf"), float("-inf")])
def test_rejects_non_finite_timeout(context, timeout):
    with pytest.raises(ReproductionRunnerError, match="finite positive"):
        call_runner(context, timeout_seconds=timeout)
