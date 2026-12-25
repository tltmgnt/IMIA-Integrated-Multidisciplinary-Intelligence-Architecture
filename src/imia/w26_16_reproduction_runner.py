"""Explicitly controlled local runner for verified reproduction packages.

This runner is opt-in and local. It is not a sandbox or trusted execution
environment; callers must provision and isolate the workspace independently.
"""
from __future__ import annotations

import math
import os
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path
from collections.abc import Mapping, Sequence
from typing import Any

from imia.w26_14_reproduction_package import (
    verify_reproduction_package,
)
from imia.w26_15_execution_evidence import create_execution_evidence

class ReproductionRunnerError(ValueError):
    """Raised when a reproduction cannot safely be prepared or captured."""


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")


def _within(root: Path, candidate: Path, field: str) -> Path:
    resolved = candidate.resolve()
    try:
        resolved.relative_to(root)
    except ValueError as exc:
        raise ReproductionRunnerError(f"{field} must remain inside workspace_root") from exc
    return resolved


def run_verified_reproduction(
    *,
    package: Mapping[str, Any],
    report: Mapping[str, Any],
    manifest: Mapping[str, Any],
    artifact_bytes: Mapping[str, bytes],
    workspace_root: str,
    allowed_executables: Sequence[str],
    output_paths: Sequence[str] = (),
    timeout_seconds: float = 300,
    extra_environment: Mapping[str, str] | None = None,
    reproducer_id: str,
    reproducer_affiliation: str,
    machine_description: str,
) -> dict[str, Any]:
    """Verify then execute argv without a shell and return captured evidence.

    The executable must be an absolute path explicitly allowlisted by the caller.
    The working directory and requested output files must resolve under the
    caller-designated workspace root. The runner does not claim sandboxing,
    machine attestation, identity authentication or independent execution.
    """
    checked = verify_reproduction_package(
        package=package, report=report, manifest=manifest, artifact_bytes=artifact_bytes
    )
    if not checked["valid"]:
        raise ReproductionRunnerError("; ".join(checked["errors"]))
    if not isinstance(timeout_seconds, (int, float)) or isinstance(timeout_seconds, bool):
        raise ReproductionRunnerError("timeout_seconds must be a finite positive number")
    if not math.isfinite(timeout_seconds) or timeout_seconds <= 0:
        raise ReproductionRunnerError("timeout_seconds must be a finite positive number")
    root = Path(workspace_root).resolve(strict=True)
    if not root.is_dir():
        raise ReproductionRunnerError("workspace_root must be a directory")
    command = package.get("command")
    if not isinstance(command, list) or not command or any(
        not isinstance(part, str) or not part for part in command
    ):
        raise ReproductionRunnerError("package command must be a non-empty argv list")
    executable = Path(command[0])
    if not executable.is_absolute():
        raise ReproductionRunnerError("package executable must be an absolute path")
    executable = executable.resolve(strict=True)
    allowed = {str(Path(item).resolve(strict=True)) for item in allowed_executables}
    if str(executable) not in allowed:
        raise ReproductionRunnerError("package executable is not explicitly allowlisted")
    if not executable.is_file() or not os.access(executable, os.X_OK):
        raise ReproductionRunnerError("allowlisted executable must be an executable file")
    cwd_value = package.get("working_directory")
    if not isinstance(cwd_value, str) or not cwd_value:
        raise ReproductionRunnerError("package working_directory is missing")
    cwd = _within(root, Path(cwd_value), "working_directory")
    if not cwd.is_dir():
        raise ReproductionRunnerError("working_directory must be an existing directory")
    if not isinstance(output_paths, Sequence) or isinstance(output_paths, (str, bytes)):
        raise ReproductionRunnerError("output_paths must be a sequence of relative paths")
    resolved_outputs: dict[str, Path] = {}
    for relative in output_paths:
        if not isinstance(relative, str) or not relative or Path(relative).is_absolute():
            raise ReproductionRunnerError("output paths must be non-empty relative paths")
        if relative in resolved_outputs:
            raise ReproductionRunnerError(f"duplicate output path: {relative}")
        resolved_outputs[relative] = _within(cwd, cwd / relative, "output path")
    env = {"PATH": os.defpath, "PYTHONIOENCODING": "utf-8"}
    if extra_environment is not None:
        if not isinstance(extra_environment, Mapping):
            raise ReproductionRunnerError("extra_environment must be a mapping")
        for key, value in extra_environment.items():
            if (not isinstance(key, str) or not key or "=" in key
                    or not isinstance(value, str)):
                raise ReproductionRunnerError("environment keys/values must be strings")
            env[key] = value

    started = _utc_now()
    began = time.monotonic()
    try:
        completed = subprocess.run(
            [str(executable), *command[1:]],
            cwd=str(cwd),
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=float(timeout_seconds),
            check=False,
            shell=False,
        )
        stdout = completed.stdout if isinstance(completed.stdout, bytes) else b""
        stderr = completed.stderr if isinstance(completed.stderr, bytes) else b""
        exit_code = completed.returncode
        timed_out = False
    except subprocess.TimeoutExpired as exc:
        stdout = exc.stdout if isinstance(exc.stdout, bytes) else b""
        stderr = exc.stderr if isinstance(exc.stderr, bytes) else b""
        exit_code = 124
        timed_out = True
    finished = _utc_now()
    captured: dict[str, bytes] = {}
    for name, path in resolved_outputs.items():
        try:
            captured[name] = path.read_bytes()
        except OSError as exc:
            raise ReproductionRunnerError(
                f"declared output artifact {name!r} could not be captured: {exc}"
            ) from exc
    evidence = create_execution_evidence(
        package=package,
        stdout=stdout,
        stderr=stderr,
        exit_code=exit_code,
        started_utc=started,
        completed_utc=finished,
        output_artifacts=captured,
        reproducer_id=reproducer_id,
        reproducer_affiliation=reproducer_affiliation,
        machine_description=machine_description,
    )
    return {
        "evidence": evidence,
        "stdout_bytes": stdout,
        "stderr_bytes": stderr,
        "output_artifacts": captured,
        "timed_out": timed_out,
        "elapsed_seconds": time.monotonic() - began,
        "runner_sandboxed": False,
        "execution_authenticated": False,
        "machine_identity_authenticated": False,
    }
