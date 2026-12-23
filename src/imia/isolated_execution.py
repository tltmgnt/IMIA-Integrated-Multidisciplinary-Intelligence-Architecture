"""Process-isolated execution for IMIA's secondary bounded solver.

A child process is a useful fault boundary, not a separate host or trust domain.
All provenance here is locally observed or caller-declared; it is not attestation.
"""
from __future__ import annotations

import json
import os
import platform
import subprocess
import sys
from hashlib import sha256
from typing import Any


SCHEMA = "imia.isolated-execution.v1"
WORKER_MODULE = "imia.isolated_worker"


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def _digest_bytes(value: bytes) -> str:
    return sha256(value).hexdigest()


def _digest(value: Any) -> str:
    return _digest_bytes(_canonical(value).encode("utf-8"))


def execute_isolated_backend(
    problem: dict[str, Any],
    *,
    primary_record: dict[str, Any],
    max_states: int = 100_000,
    timeout_seconds: float = 10.0,
    execution_id: str,
    environment: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Execute the secondary backend in a child process and retain its evidence."""
    if not isinstance(problem, dict):
        raise ValueError("problem must be an object")
    if primary_record.get("schema") != "imia.computational-experiment/1.0":
        raise ValueError("primary_record must be a retained IMIA experiment")
    problem_digest = _digest(problem)
    if primary_record.get("problem_digest") != problem_digest:
        raise ValueError("primary experiment problem does not match reproduction input")
    if not isinstance(execution_id, str) or not execution_id.strip():
        raise ValueError("execution_id must be a non-empty string")
    if isinstance(max_states, bool) or not isinstance(max_states, int) or max_states <= 0:
        raise ValueError("max_states must be a positive integer")
    if isinstance(timeout_seconds, bool) or not isinstance(timeout_seconds, (int, float)) or timeout_seconds <= 0:
        raise ValueError("timeout_seconds must be positive")

    request = _canonical({"problem": problem, "max_states": max_states}).encode("utf-8")
    child_env = os.environ.copy()
    if environment:
        child_env.update(environment)
    child_env.setdefault("PYTHONIOENCODING", "utf-8")
    command = [sys.executable, "-m", WORKER_MODULE]
    base = {
        "schema": SCHEMA,
        "execution_id": execution_id,
        "problem_digest": problem_digest,
        "request_digest": _digest_bytes(request),
        "command": command,
        "python_executable": sys.executable,
        "python_version": platform.python_version(),
        "host_platform": platform.platform(),
        "backend_module": WORKER_MODULE,
        "backend_version": "1.0.0",
        "isolation_boundary": "CHILD_PROCESS_SAME_HOST",
        "hardware_attestation": False,
        "separate_trust_domain": False,
        "knowledge_promoted": False,
        "policy_activated": False,
        "empirical_replication_established": False,
        "scientific_truth_established": False,
        "requires_human_review": True,
    }
    try:
        completed = subprocess.run(
            command,
            input=request,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=float(timeout_seconds),
            check=False,
            shell=False,
            env=child_env,
        )
    except subprocess.TimeoutExpired as exc:
        stdout = exc.stdout or b""
        stderr = exc.stderr or b""
        if isinstance(stdout, str):
            stdout = stdout.encode("utf-8", errors="replace")
        if isinstance(stderr, str):
            stderr = stderr.encode("utf-8", errors="replace")
        return {
            **base,
            "status": "TIMED_OUT",
            "return_code": None,
            "stdout": stdout.decode("utf-8", errors="replace"),
            "stderr": stderr.decode("utf-8", errors="replace"),
            "stdout_digest": _digest_bytes(stdout),
            "stderr_digest": _digest_bytes(stderr),
            "result": None,
            "result_digest": None,
            "primary_result_digest": primary_record.get("result_digest"),
            "comparison_status": "INSUFFICIENT_EVIDENCE",
        }

    stdout, stderr = completed.stdout, completed.stderr
    stdout_text = stdout.decode("utf-8", errors="replace")
    stderr_text = stderr.decode("utf-8", errors="replace")
    retained = {
        "stdout": stdout_text,
        "stderr": stderr_text,
        "stdout_digest": _digest_bytes(stdout),
        "stderr_digest": _digest_bytes(stderr),
        "return_code": completed.returncode,
    }
    if completed.returncode != 0:
        status, comparison = "NONZERO_EXIT", "INSUFFICIENT_EVIDENCE"
        result = None
    else:
        try:
            result = json.loads(stdout_text)
        except (json.JSONDecodeError, UnicodeDecodeError):
            status, comparison, result = "INVALID_OUTPUT", "INSUFFICIENT_EVIDENCE", None
        else:
            if not isinstance(result, dict) or result.get("schema") != "imia.independent-backend-result.v1":
                status, comparison, result = "INVALID_OUTPUT", "INSUFFICIENT_EVIDENCE", None
            elif result.get("problem_digest") != problem_digest:
                status, comparison = "PROBLEM_DIGEST_MISMATCH", "INCOMPARABLE"
            else:
                projection = result.get("result_projection")
                if not isinstance(projection, dict) or _digest(projection) != result.get("result_digest"):
                    status, comparison = "RESULT_DIGEST_INVALID", "INSUFFICIENT_EVIDENCE"
                elif result.get("result_digest") != primary_record.get("result_digest"):
                    status, comparison = "COMPLETED", "DIVERGENCE"
                else:
                    status, comparison = "COMPLETED", "MATCH"
    return {
        **base,
        **retained,
        "status": status,
        "result": result,
        "result_digest": result.get("result_digest") if isinstance(result, dict) else None,
        "primary_result_digest": primary_record.get("result_digest"),
        "comparison_status": comparison,
    }
