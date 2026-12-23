import json
import subprocess

import pytest

from imia.container_execution import execute_container_backend
from imia.experiment import create_experiment_record


IMAGE = "registry.example/imia-worker@sha256:" + "a" * 64


def problem():
    return {
        "problem_id": "container-small",
        "title": "Bounded production planning",
        "variables": {"x": {"min": 0, "max": 3}, "y": {"min": 0, "max": 3}},
        "objective": {"sense": "max", "coefficients": {"x": 2, "y": 1}},
        "constraints": [{"name": "capacity", "coefficients": {"x": 1, "y": 1},
                         "sense": "<=", "rhs": 3}],
    }


def test_digest_pin_is_mandatory_before_runtime_discovery():
    p = problem()
    with pytest.raises(ValueError, match="sha256"):
        execute_container_backend(
            p, primary_record=create_experiment_record(p), image="imia-worker:latest",
            execution_id="pin-check",
        )


def test_container_command_enforces_declared_security_policy(monkeypatch):
    p = problem()
    primary = create_experiment_record(p)
    monkeypatch.setattr("imia.container_execution._resolve_runtime", lambda _: "/usr/bin/docker")
    monkeypatch.setattr("imia.container_execution._runtime_version", lambda *a: "27.0")
    # platform.platform() may call subprocess.run(["uname", ...]); keep this
    # test's subprocess mock scoped to the OCI runtime invocation.
    monkeypatch.setattr("imia.container_execution.platform.platform", lambda: "test-host")
    from imia.experiment import _replay_projection
    from imia.isolated_execution import _digest
    projection = _replay_projection(primary["run_artifact"])
    output = {"schema": "imia.independent-backend-result.v1",
              "problem_digest": primary["problem_digest"],
              "result_projection": projection, "result_digest": _digest(projection)}
    seen = {}

    def fake_run(command, **kwargs):
        seen["command"] = command
        seen["input"] = json.loads(kwargs["input"])
        return subprocess.CompletedProcess(command, 0, json.dumps(output).encode(), b"")

    monkeypatch.setattr("imia.container_execution.subprocess.run", fake_run)
    result = execute_container_backend(
        p, primary_record=primary, image=IMAGE, execution_id="container-test",
    )
    command = seen["command"]
    for flag in ("--network=none", "--read-only", "--cap-drop=ALL",
                 "--security-opt=no-new-privileges", "--pids-limit", "--memory",
                 "--cpus", "--user", "--tmpfs", "--mount"):
        assert flag in command
    assert "65532:65532" in command
    assert result["status"] == "COMPLETED"
    assert result["comparison_status"] == "MATCH"
    assert result["container_boundary"] == "OCI_SAME_HOST_SHARED_KERNEL"
    assert result["knowledge_promoted"] is False
    assert result["policy_activated"] is False


def test_missing_runtime_fails_closed(monkeypatch):
    p = problem()
    monkeypatch.setattr("imia.container_execution.shutil.which", lambda _: None)
    with pytest.raises(RuntimeError, match="fails closed"):
        execute_container_backend(
            p, primary_record=create_experiment_record(p), image=IMAGE,
            execution_id="no-runtime",
        )


def test_nonzero_exit_is_insufficient_evidence(monkeypatch):
    p = problem()
    primary = create_experiment_record(p)
    monkeypatch.setattr("imia.container_execution._resolve_runtime", lambda _: "/usr/bin/podman")
    monkeypatch.setattr("imia.container_execution._runtime_version", lambda *a: "5.0")
    monkeypatch.setattr(
        "imia.container_execution.subprocess.run",
        lambda command, **kwargs: subprocess.CompletedProcess(command, 125, b"", b"runtime denied"),
    )
    result = execute_container_backend(
        p, primary_record=primary, image=IMAGE, execution_id="runtime-denied",
    )
    assert result["status"] == "NONZERO_EXIT"
    assert result["comparison_status"] == "INSUFFICIENT_EVIDENCE"


def test_invalid_resource_bounds_are_rejected():
    p = problem()
    with pytest.raises(ValueError, match="pids_limit"):
        execute_container_backend(
            p, primary_record=create_experiment_record(p), image=IMAGE,
            execution_id="bad-pids", pids_limit=0,
        )


def test_problem_mismatch_is_rejected():
    p = problem()
    primary = create_experiment_record(p)
    p["problem_id"] = "changed"
    with pytest.raises(ValueError, match="does not match"):
        execute_container_backend(
            p, primary_record=primary, image=IMAGE, execution_id="bad-problem",
        )
