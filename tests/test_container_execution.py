import json
import subprocess

import pytest

from imia.container_execution import execute_container_backend, verify_inspected_policy
from imia.experiment import create_experiment_record, _replay_projection
from imia.isolated_execution import _digest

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


def inspected(workspace, image=IMAGE):
    return [{
        "Config": {"Image": image, "User": "65532:65532"},
        "HostConfig": {
            "NetworkMode": "none", "ReadonlyRootfs": True, "CapDrop": ["ALL"],
            "SecurityOpt": ["no-new-privileges:true"], "Memory": 1_073_741_824,
            "NanoCpus": 1_000_000_000, "PidsLimit": 64,
            "Tmpfs": {"/tmp": "rw,noexec,nosuid,nodev,size=67108864"},
            "Ulimits": [
                {"Name": "fsize", "Soft": 1_048_576, "Hard": 1_048_576},
                {"Name": "nofile", "Soft": 64, "Hard": 64},
            ],
            "Privileged": False,
        },
        "Mounts": [{"Type": "bind", "Source": workspace, "Destination": "/work", "RW": True}],
    }]


def test_inspect_policy_verifier_accepts_expected_config(tmp_path):
    evidence = verify_inspected_policy(
        inspected(str(tmp_path)), image=IMAGE, workspace=str(tmp_path),
        memory_bytes=1_073_741_824, cpu_count=1.0, pids_limit=64,
        tmpfs_bytes=67_108_864, output_file_bytes=1_048_576, open_files=64,
    )
    assert evidence["verified"] is True
    assert evidence["cryptographically_attested"] is False
    assert evidence["checks"]["network_none"] is True


def test_inspect_policy_verifier_rejects_network_or_rootfs_relaxation(tmp_path):
    payload = inspected(str(tmp_path))
    payload[0]["HostConfig"]["NetworkMode"] = "bridge"
    payload[0]["HostConfig"]["ReadonlyRootfs"] = False
    with pytest.raises(RuntimeError, match="network_none.*read_only_root"):
        verify_inspected_policy(
            payload, image=IMAGE, workspace=str(tmp_path), memory_bytes=1_073_741_824,
            cpu_count=1.0, pids_limit=64, tmpfs_bytes=67_108_864,
            output_file_bytes=1_048_576, open_files=64,
        )


def _install_runtime_mock(monkeypatch, primary, workspace_holder, *, policy_ok=True, exit_code=0):
    monkeypatch.setattr("imia.container_execution._resolve_docker", lambda _: "/usr/bin/docker")
    monkeypatch.setattr("imia.container_execution._runtime_version", lambda *a: "27.0")
    monkeypatch.setattr("imia.container_execution.platform.platform", lambda: "test-host")
    projection = _replay_projection(primary["run_artifact"])
    worker_output = {
        "schema": "imia.independent-backend-result.v1",
        "problem_digest": primary["problem_digest"],
        "result_projection": projection,
        "result_digest": _digest(projection),
    }
    calls = []
    def fake_run(command, timeout, input_bytes=None):
        calls.append(command)
        op = command[1]
        if op == "create":
            mount_arg = command[command.index("--mount") + 1]
            workspace = mount_arg.split("src=", 1)[1].split(",dst=", 1)[0]
            workspace_holder["path"] = workspace
            return subprocess.CompletedProcess(command, 0, b"0123456789ab\n", b"")
        if op == "inspect":
            payload = inspected(workspace_holder["path"])
            if not policy_ok:
                payload[0]["HostConfig"]["NetworkMode"] = "bridge"
            return subprocess.CompletedProcess(command, 0, json.dumps(payload).encode(), b"")
        if op == "start":
            return subprocess.CompletedProcess(command, 0, json.dumps(worker_output).encode(), b"")
        if op == "wait":
            return subprocess.CompletedProcess(command, 0, str(exit_code).encode(), b"")
        if op == "rm":
            return subprocess.CompletedProcess(command, 0, b"", b"")
        raise AssertionError(command)
    monkeypatch.setattr("imia.container_execution._run", fake_run)
    return calls


def test_container_execution_inspects_policy_before_start_and_retains_evidence(monkeypatch):
    p = problem()
    primary = create_experiment_record(p)
    holder = {}
    calls = _install_runtime_mock(monkeypatch, primary, holder)
    result = execute_container_backend(
        p, primary_record=primary, image=IMAGE, execution_id="runtime-verified",
    )
    ops = [command[1] for command in calls]
    assert ops.index("inspect") < ops.index("start")
    assert result["status"] == "COMPLETED"
    assert result["comparison_status"] == "MATCH"
    assert result["runtime_policy_verified"] is True
    assert result["runtime_policy_evidence"]["observation_kind"] == "LOCAL_DOCKER_INSPECT_BEFORE_START"
    assert result["cryptographic_attestation"] is False
    assert result["knowledge_promoted"] is False
    assert result["policy_activated"] is False


def test_policy_mismatch_prevents_worker_start(monkeypatch):
    p = problem()
    primary = create_experiment_record(p)
    calls = _install_runtime_mock(monkeypatch, primary, {}, policy_ok=False)
    result = execute_container_backend(
        p, primary_record=primary, image=IMAGE, execution_id="reject-policy",
    )
    assert result["status"] == "POLICY_REJECTED"
    assert result["runtime_policy_verified"] is False
    assert "start" not in [command[1] for command in calls]
    assert "rm" in [command[1] for command in calls]


def test_missing_runtime_fails_closed(monkeypatch):
    monkeypatch.setattr("imia.container_execution.shutil.which", lambda _: None)
    with pytest.raises(RuntimeError, match="fails closed"):
        execute_container_backend(
            problem(), primary_record=create_experiment_record(problem()),
            image=IMAGE, execution_id="no-runtime",
        )


def test_digest_pin_and_resource_bounds_are_validated():
    p = problem()
    primary = create_experiment_record(p)
    with pytest.raises(ValueError, match="sha256"):
        execute_container_backend(p, primary_record=primary, image="imia:latest", execution_id="mutable")
    with pytest.raises(ValueError, match="pids_limit"):
        execute_container_backend(p, primary_record=primary, image=IMAGE, execution_id="bad", pids_limit=0)


def test_worker_nonzero_exit_is_not_compared(monkeypatch):
    p = problem()
    primary = create_experiment_record(p)
    _install_runtime_mock(monkeypatch, primary, {}, exit_code=2)
    result = execute_container_backend(p, primary_record=primary, image=IMAGE, execution_id="failed-worker")
    assert result["status"] == "NONZERO_EXIT"
    assert result["comparison_status"] == "INSUFFICIENT_EVIDENCE"
