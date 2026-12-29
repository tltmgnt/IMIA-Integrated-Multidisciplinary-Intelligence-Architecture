"""Bounded external reproduction execution and append-only replay receipts.

This runner provides process-level controls, not an OS/container security sandbox.
Declared operator and implementation identifiers are provenance metadata, not
authenticated identities. A successful run is bounded execution evidence only.
"""
from __future__ import annotations

import hashlib
import os
import re
import signal
import subprocess
import tempfile
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from imia.research_event_store import (
    ZERO_DIGEST,
    ResearchEventIntegrityError,
    ResearchEventStore,
    canonical_json,
    event_digest,
)

EVENT_TYPE = "INDEPENDENT_REPLAY_EXECUTION_RECORDED"
_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_COMMIT = re.compile(r"^[0-9a-f]{40}$")


@dataclass(frozen=True)
class ReplayResult:
    run_id: str
    status: str
    command: tuple[str, ...]
    source_commit: str
    input_digest: str
    output_digest: str
    stderr_digest: str
    output_bytes: int
    stderr_bytes: int
    exit_code: int | None
    timed_out: bool
    output_limit_exceeded: bool
    expected_output_digest: str | None
    output_matches_expected: bool | None
    implementation_id: str
    operator_id: str
    environment_id: str
    environment_fingerprint: str
    duration_seconds: float
    stdout: bytes
    stderr: bytes


def _required_text(value: str, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} is required")
    return value.strip()


def _safe_filename(value: str) -> str:
    path = PurePosixPath(value)
    if path.is_absolute() or len(path.parts) != 1 or value in ("", ".", ".."):
        raise ValueError("input_filename must be a simple relative filename")
    if "\\" in value or "\x00" in value:
        raise ValueError("input_filename contains an unsafe character")
    return value


def _kill_process(process: subprocess.Popen[bytes]) -> None:
    if os.name == "posix":
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    else:
        process.kill()


def execute_reproduction(
    *,
    run_id: str,
    command: Sequence[str],
    input_bytes: bytes,
    source_commit: str,
    implementation_id: str,
    operator_id: str,
    environment_id: str,
    input_filename: str = "input.bin",
    expected_output_digest: str | None = None,
    timeout_seconds: float = 30.0,
    max_output_bytes: int = 1_048_576,
    environment: Mapping[str, str] | None = None,
) -> ReplayResult:
    """Execute one command in a fresh temporary directory and capture bounded output.

    The command is passed as an argv sequence with shell=False. Only the named
    input file is materialized. On POSIX, the child receives a file-size limit
    and is killed as a process group on timeout. This is not a network, syscall,
    memory, or privilege sandbox; use an external sandbox for hostile workloads.
    """
    run_id = _required_text(run_id, "run_id")
    implementation_id = _required_text(implementation_id, "implementation_id")
    operator_id = _required_text(operator_id, "operator_id")
    environment_id = _required_text(environment_id, "environment_id")
    if len({implementation_id, operator_id, environment_id}) != 3:
        raise ValueError("implementation, operator, and environment identifiers must differ")
    if not isinstance(command, (list, tuple)) or not command or any(
        not isinstance(part, str) or not part for part in command
    ):
        raise ValueError("command must be a nonempty sequence of nonempty strings")
    if not isinstance(input_bytes, bytes):
        raise TypeError("input_bytes must be bytes")
    if not isinstance(source_commit, str) or not _COMMIT.fullmatch(source_commit):
        raise ValueError("source_commit must be a lowercase 40-character commit SHA")
    if expected_output_digest is not None and (
        not isinstance(expected_output_digest, str) or not _SHA256.fullmatch(expected_output_digest)
    ):
        raise ValueError("expected_output_digest must be a lowercase SHA-256 digest")
    if isinstance(timeout_seconds, bool) or not isinstance(timeout_seconds, (int, float)) or not (
        0 < timeout_seconds <= 3600
    ):
        raise ValueError("timeout_seconds must be greater than 0 and at most 3600")
    if isinstance(max_output_bytes, bool) or not isinstance(max_output_bytes, int) or not (
        1 <= max_output_bytes <= 64 * 1024 * 1024
    ):
        raise ValueError("max_output_bytes must be between 1 byte and 64 MiB")
    filename = _safe_filename(input_filename)
    if environment is not None and (
        not isinstance(environment, Mapping)
        or any(not isinstance(k, str) or not isinstance(v, str) for k, v in environment.items())
    ):
        raise ValueError("environment must map strings to strings")

    child_env = {}
    for key in ("PATH", "SYSTEMROOT", "WINDIR", "HOME", "TMPDIR", "TEMP", "TMP"):
        if key in os.environ:
            child_env[key] = os.environ[key]
    if environment:
        child_env.update(environment)
    input_digest = hashlib.sha256(input_bytes).hexdigest()
    env_fingerprint = hashlib.sha256(canonical_json({
        "platform": os.name,
        "python": os.sys.version.split()[0],
        "environment_keys": sorted(child_env),
    }).encode("utf-8")).hexdigest()

    with tempfile.TemporaryDirectory(prefix="imia-replay-") as directory:
        workdir = Path(directory)
        input_path = workdir / filename
        input_path.write_bytes(input_bytes)
        input_path.chmod(0o400)
        stdout_path, stderr_path = workdir / "stdout.bin", workdir / "stderr.bin"
        started = os.times().elapsed
        timed_out = False
        with stdout_path.open("wb") as stdout_file, stderr_path.open("wb") as stderr_file:
            kwargs = {}
            if os.name == "posix":
                import resource

                def limits() -> None:
                    resource.setrlimit(resource.RLIMIT_FSIZE, (max_output_bytes, max_output_bytes))
                    resource.setrlimit(resource.RLIMIT_NOFILE, (64, 64))

                kwargs["preexec_fn"] = limits
                kwargs["start_new_session"] = True
            process = subprocess.Popen(
                list(command), cwd=workdir, env=child_env, stdin=subprocess.DEVNULL,
                stdout=stdout_file, stderr=stderr_file, shell=False, **kwargs,
            )
            try:
                exit_code = process.wait(timeout=float(timeout_seconds))
            except subprocess.TimeoutExpired:
                timed_out = True
                _kill_process(process)
                exit_code = process.wait()
        duration = max(0.0, os.times().elapsed - started)
        stdout = stdout_path.read_bytes()
        stderr = stderr_path.read_bytes()

    output_limit = (
        len(stdout) >= max_output_bytes
        or len(stderr) >= max_output_bytes
        or (os.name == "posix" and exit_code == -signal.SIGXFSZ)
    )
    output_digest = hashlib.sha256(stdout).hexdigest()
    stderr_digest = hashlib.sha256(stderr).hexdigest()
    matches = None if expected_output_digest is None else output_digest == expected_output_digest
    if timed_out:
        status = "TIMEOUT"
    elif output_limit:
        status = "OUTPUT_LIMIT_EXCEEDED"
    elif exit_code != 0:
        status = "EXIT_NONZERO"
    elif matches is False:
        status = "OUTPUT_MISMATCH"
    else:
        status = "COMPLETED"
    return ReplayResult(
        run_id, status, tuple(command), source_commit, input_digest, output_digest,
        stderr_digest, len(stdout), len(stderr), exit_code, timed_out, output_limit,
        expected_output_digest, matches, implementation_id, operator_id, environment_id,
        env_fingerprint, duration, stdout, stderr,
    )


def record_replay_result(
    store: ResearchEventStore,
    session_id: str,
    result: ReplayResult,
) -> dict:
    """Append an idempotent replay receipt; never promotes evidence or claim state."""
    if not isinstance(store, ResearchEventStore):
        raise TypeError("store must be a ResearchEventStore")
    session_id = _required_text(session_id, "session_id")
    if not isinstance(result, ReplayResult):
        raise TypeError("result must be a ReplayResult")
    payload = {
        "run_id": result.run_id,
        "status": result.status,
        "command": list(result.command),
        "source_commit": result.source_commit,
        "input_digest": result.input_digest,
        "output_digest": result.output_digest,
        "stderr_digest": result.stderr_digest,
        "output_bytes": result.output_bytes,
        "stderr_bytes": result.stderr_bytes,
        "exit_code": result.exit_code,
        "timed_out": result.timed_out,
        "output_limit_exceeded": result.output_limit_exceeded,
        "expected_output_digest": result.expected_output_digest,
        "output_matches_expected": result.output_matches_expected,
        "implementation_id": result.implementation_id,
        "operator_id": result.operator_id,
        "environment_id": result.environment_id,
        "environment_fingerprint": result.environment_fingerprint,
        "duration_seconds": result.duration_seconds,
        "identity_authentication": "NOT_ESTABLISHED",
        "independent_execution": "EXECUTED_BY_THIS_RUNNER_DECLARED_PROVENANCE_UNAUTHENTICATED",
        "claim_state_transition": "NONE",
        "evidence_promotion": "NOT_AUTHORIZED",
        "tect_x_governance": "REVIEW_REQUIRED",
    }
    # Runtime duration is diagnostic metadata, not replay identity. Excluding it
    # lets an identical retry remain idempotent when wall-clock timing varies.
    fingerprint_payload = {key: value for key, value in payload.items() if key != "duration_seconds"}
    fingerprint = hashlib.sha256(canonical_json(fingerprint_payload).encode("utf-8")).hexdigest()
    history = store.read_events(session_id)
    prior = [
        event for event in history
        if event.get("event_type") == EVENT_TYPE
        and event.get("payload", {}).get("run_id") == result.run_id
    ]
    if len(prior) > 1:
        raise ResearchEventIntegrityError("multiple replay receipts exist for run")
    if prior:
        if prior[0]["payload"].get("record_fingerprint") != fingerprint:
            raise ValueError("run_id already has a different replay receipt")
        return prior[0]
    event = {
        "sequence": len(history),
        "event_type": EVENT_TYPE,
        "payload": {**payload, "record_fingerprint": fingerprint},
        "previous_digest": history[-1]["event_digest"] if history else ZERO_DIGEST,
    }
    event["event_digest"] = event_digest(event)
    try:
        store.append_event(session_id, event)
    except ResearchEventIntegrityError:
        concurrent = [
            item for item in store.read_events(session_id)
            if item.get("event_type") == EVENT_TYPE
            and item.get("payload", {}).get("run_id") == result.run_id
        ]
        if len(concurrent) != 1 or concurrent[0]["payload"].get("record_fingerprint") != fingerprint:
            raise
        return concurrent[0]
    return event
