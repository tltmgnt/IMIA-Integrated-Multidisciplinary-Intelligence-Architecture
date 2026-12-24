import subprocess

import pytest

from imia.experiment import create_experiment_record
from imia.isolated_execution import execute_isolated_backend
from imia.sandbox import ExecutionLimits


def problem():
    return {
        "problem_id": "sandbox-small",
        "title": "Bounded production planning",
        "variables": {"x": {"min": 0, "max": 3}, "y": {"min": 0, "max": 3}},
        "objective": {"sense": "max", "coefficients": {"x": 2, "y": 1}},
        "constraints": [
            {"name": "capacity", "coefficients": {"x": 1, "y": 1}, "sense": "<=", "rhs": 3}
        ],
    }


def run(**kwargs):
    p = problem()
    return execute_isolated_backend(
        p, primary_record=create_experiment_record(p),
        execution_id="sandbox-test-run", **kwargs
    )


@pytest.mark.skipif(__import__("os").name != "posix", reason="POSIX resource limits required")
def test_limited_worker_reproduces_and_reports_applied_limits():
    result = run()
    assert result["status"] == "COMPLETED"
    assert result["comparison_status"] == "MATCH"
    assert result["isolation_boundary"] == "CHILD_PROCESS_TEMP_CWD_POSIX_RLIMITS"
    assert result["environment_policy"] == "MINIMAL_ALLOWLIST"
    assert result["filesystem_isolation"] is False
    assert result["network_isolation"] is False
    assert result["result"]["worker_provenance"]["resource_limits_enforced"] is True
    assert result["result"]["worker_provenance"]["applied_resource_limits"]["cpu_seconds"] == 10


def test_invalid_memory_limit_is_rejected_before_launch():
    with pytest.raises(ValueError, match="memory_bytes"):
        run(limits=ExecutionLimits(memory_bytes=1024))


def test_invalid_cpu_limit_is_rejected_before_launch():
    with pytest.raises(ValueError, match="cpu_seconds"):
        run(limits=ExecutionLimits(cpu_seconds=0))


def test_timeout_remains_insufficient_evidence(monkeypatch):
    def timeout(*args, **kwargs):
        raise subprocess.TimeoutExpired(args[0], kwargs["timeout"], output=b"partial")
    monkeypatch.setattr(subprocess, "run", timeout)
    result = run(timeout_seconds=0.001)
    assert result["status"] == "TIMED_OUT"
    assert result["comparison_status"] == "INSUFFICIENT_EVIDENCE"


def test_problem_identity_mismatch_rejected():
    p = problem()
    record = create_experiment_record(p)
    changed = problem()
    changed["problem_id"] = "different"
    with pytest.raises(ValueError, match="does not match"):
        execute_isolated_backend(
            changed, primary_record=record, execution_id="mismatch"
        )


def test_nonzero_worker_exit_is_not_compared(monkeypatch):
    class Completed:
        returncode = 9
        stdout = b""
        stderr = b"resource limit"
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: Completed())
    result = run()
    assert result["status"] == "NONZERO_EXIT"
    assert result["comparison_status"] == "INSUFFICIENT_EVIDENCE"
