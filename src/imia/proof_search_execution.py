"""Controlled, candidate-specific prover execution boundary.

This module never invokes a shell or launches a process itself. A caller must
explicitly inject a trusted runner. Runner output is execution evidence only;
it cannot promote a proof obligation or establish independent correctness.
"""
from dataclasses import dataclass
import hashlib
import json
import re
from typing import Callable


@dataclass(frozen=True)
class ProofSearchRequest:
    candidate_id: str
    problem_id: str
    statement: str
    source_sha256: str
    runner_profile: str
    arguments: tuple[str, ...] = ()
    lean_version: str = ""
    timeout_seconds: int = 120
    max_output_bytes: int = 1_000_000


@dataclass(frozen=True)
class RunnerResult:
    runner_id: str
    returncode: int | None
    stdout: str = ""
    stderr: str = ""
    timed_out: bool = False


@dataclass(frozen=True)
class ProofSearchExecution:
    candidate_id: str
    problem_id: str
    statement_sha256: str
    source_sha256: str
    runner_profile: str
    runner_id: str | None
    arguments: tuple[str, ...]
    lean_version: str
    timeout_seconds: int
    status: str
    returncode: int | None
    stdout: str
    stderr: str
    result_sha256: str
    proof_validity: str = "NOT_VERIFIED"


Runner = Callable[[ProofSearchRequest], RunnerResult]


def _sha256(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _validate_request(request: ProofSearchRequest) -> None:
    if not isinstance(request, ProofSearchRequest):
        raise ValueError("request must be a ProofSearchRequest")
    for name in ("candidate_id", "problem_id", "statement", "runner_profile"):
        value = getattr(request, name)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(name + " is required")
    if not re.fullmatch(r"[0-9a-f]{64}", request.source_sha256):
        raise ValueError("invalid source digest")
    if not isinstance(request.arguments, tuple) or any(
        not isinstance(arg, str) or not arg for arg in request.arguments
    ):
        raise ValueError("arguments must be a tuple of non-empty strings")
    if not isinstance(request.lean_version, str):
        raise ValueError("lean_version must be a string")
    if isinstance(request.timeout_seconds, bool) or not isinstance(request.timeout_seconds, int) or request.timeout_seconds < 1:
        raise ValueError("timeout_seconds must be a positive integer")
    if isinstance(request.max_output_bytes, bool) or not isinstance(request.max_output_bytes, int) or request.max_output_bytes < 0:
        raise ValueError("max_output_bytes must be a nonnegative integer")


def _make_record(request: ProofSearchRequest, status: str,
                 runner_id: str | None = None, returncode: int | None = None,
                 stdout: str = "", stderr: str = "") -> ProofSearchExecution:
    statement_digest = _sha256(request.statement.encode("utf-8"))
    payload = {
        "candidate_id": request.candidate_id,
        "problem_id": request.problem_id,
        "statement_sha256": statement_digest,
        "source_sha256": request.source_sha256,
        "runner_profile": request.runner_profile,
        "runner_id": runner_id,
        "arguments": list(request.arguments),
        "lean_version": request.lean_version,
        "timeout_seconds": request.timeout_seconds,
        "status": status,
        "returncode": returncode,
        "stdout": stdout,
        "stderr": stderr,
        "proof_validity": "NOT_VERIFIED",
    }
    digest = _sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode())
    return ProofSearchExecution(
        candidate_id=request.candidate_id,
        problem_id=request.problem_id,
        statement_sha256=statement_digest,
        source_sha256=request.source_sha256,
        runner_profile=request.runner_profile,
        runner_id=runner_id,
        arguments=request.arguments,
        lean_version=request.lean_version,
        timeout_seconds=request.timeout_seconds,
        status=status,
        returncode=returncode,
        stdout=stdout,
        stderr=stderr,
        result_sha256=digest,
    )


def execute_proof_search(
    request: ProofSearchRequest,
    runner: Runner | None = None,
) -> ProofSearchExecution:
    """Request execution through an explicitly injected trusted runner.

    With no runner, return NOT_RUN. No shell, subprocess, network, or filesystem
    operation is performed here. A runner exception is captured as FAILED.
    Output is bounded by UTF-8 byte length. Exit code zero means only that the
    injected runner reported success; proof_validity always remains NOT_VERIFIED.
    """
    _validate_request(request)
    if runner is None:
        return _make_record(request, "NOT_RUN")
    try:
        result = runner(request)
        if not isinstance(result, RunnerResult):
            raise ValueError("runner must return RunnerResult")
        if not isinstance(result.runner_id, str) or not result.runner_id.strip():
            raise ValueError("runner_id is required")
        if result.returncode is not None and (
            isinstance(result.returncode, bool) or not isinstance(result.returncode, int)
        ):
            raise ValueError("returncode must be an integer or None")
        if not isinstance(result.stdout, str) or not isinstance(result.stderr, str):
            raise ValueError("runner output must be text")
        if not isinstance(result.timed_out, bool):
            raise ValueError("timed_out must be boolean")
        stdout = result.stdout
        stderr = result.stderr
        if len(stdout.encode("utf-8")) + len(stderr.encode("utf-8")) > request.max_output_bytes:
            return _make_record(request, "FAILED", result.runner_id,
                                result.returncode, "", "OUTPUT_LIMIT_EXCEEDED")
        if result.timed_out:
            status = "TIMED_OUT"
        elif result.returncode is None or result.returncode != 0:
            status = "FAILED"
        else:
            status = "EXECUTED"
        return _make_record(request, status, result.runner_id,
                            result.returncode, stdout, stderr)
    except Exception as exc:
        # Exception text is intentionally not persisted: it may contain secrets.
        return _make_record(request, "FAILED", stderr="RUNNER_ERROR:" + type(exc).__name__)
