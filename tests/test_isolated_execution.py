import json
import subprocess

import pytest

from imia.experiment import create_experiment_record
from imia.isolated_execution import execute_isolated_backend


def problem():
    return {
        "problem_id": "isolated-small",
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
        execution_id="isolated-test-run", **kwargs
    )


def test_child_process_reproduces_primary_result_and_retains_provenance():
    result = run()
    assert result["status"] == "COMPLETED"
    assert result["comparison_status"] == "MATCH"
    assert result["return_code"] == 0
    assert result["stdout_digest"]
    assert result["stderr_digest"]
    assert result["result"]["worker_provenance"]["pid"] != 0
    assert result["isolation_boundary"] == "CHILD_PROCESS_TEMP_CWD_POSIX_RLIMITS"
    assert result["hardware_attestation"] is False
    assert result["requires_human_review"] is True


def test_problem_mismatch_is_rejected_before_child_launch():
    p = problem()
    record = create_experiment_record(p)
    changed = problem()
    changed["problem_id"] = "other"
    with pytest.raises(ValueError, match="does not match"):
        execute_isolated_backend(
            changed, primary_record=record, execution_id="mismatch"
        )


def test_timeout_is_retained_as_insufficient_evidence(monkeypatch):
    def timeout(*args, **kwargs):
        raise subprocess.TimeoutExpired(args[0], kwargs["timeout"], output=b"partial")
    monkeypatch.setattr(subprocess, "run", timeout)
    result = run(timeout_seconds=0.001)
    assert result["status"] == "TIMED_OUT"
    assert result["comparison_status"] == "INSUFFICIENT_EVIDENCE"
    assert result["stdout_digest"]


def test_nonzero_exit_is_not_compared(monkeypatch):
    class Completed:
        returncode = 7
        stdout = b""
        stderr = b"worker failed"
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: Completed())
    result = run()
    assert result["status"] == "NONZERO_EXIT"
    assert result["comparison_status"] == "INSUFFICIENT_EVIDENCE"


def test_malformed_worker_output_is_not_accepted(monkeypatch):
    class Completed:
        returncode = 0
        stdout = b"{not-json"
        stderr = b""
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: Completed())
    result = run()
    assert result["status"] == "INVALID_OUTPUT"
    assert result["result"] is None


def test_state_budget_error_is_retained_as_nonzero_exit():
    result = run(max_states=1)
    assert result["status"] == "NONZERO_EXIT"
    assert result["comparison_status"] == "INSUFFICIENT_EVIDENCE"


def test_timeout_and_invalid_bounds_are_rejected():
    p = problem()
    record = create_experiment_record(p)
    with pytest.raises(ValueError, match="timeout_seconds"):
        execute_isolated_backend(
            p, primary_record=record, execution_id="bad-timeout", timeout_seconds=0
        )
