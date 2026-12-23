"""OCI-container execution for the fixed bounded IMIA worker.

This is a same-host container boundary, not a VM or separate kernel. The
runtime/daemon and host administrator remain trusted. No process-isolation
fallback is attempted when a container runtime is unavailable.
"""
from __future__ import annotations

import json
import os
import platform
import re
import shutil
import subprocess
import tempfile
import time
from hashlib import sha256
from pathlib import Path
from typing import Any

from imia.isolated_execution import _canonical, _digest, _digest_bytes

SCHEMA = "imia.container-execution.v1"
_PINNED_IMAGE = re.compile(r"^[^\s@]+@sha256:[0-9a-f]{64}$")
_RUNTIME_NAMES = ("docker", "podman")


def _resolve_runtime(runtime: str | None) -> str:
    if runtime is not None:
        if runtime not in _RUNTIME_NAMES:
            raise ValueError("runtime must be 'docker' or 'podman'")
        resolved = shutil.which(runtime)
        if not resolved:
            raise RuntimeError(f"requested container runtime is unavailable: {runtime}")
        return resolved
    for name in _RUNTIME_NAMES:
        resolved = shutil.which(name)
        if resolved:
            return resolved
    raise RuntimeError("no supported OCI runtime found; container execution fails closed")


def _runtime_version(executable: str, timeout_seconds: float) -> str:
    completed = subprocess.run(
        [executable, "version", "--format", "{{.Client.Version}}"],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout_seconds,
        check=False, shell=False, close_fds=True,
    )
    if completed.returncode != 0:
        raise RuntimeError("container runtime version check failed")
    version = completed.stdout.decode("utf-8", errors="replace").strip()
    if not version:
        raise RuntimeError("container runtime returned an empty version")
    return version


def execute_container_backend(
    problem: dict[str, Any],
    *,
    primary_record: dict[str, Any],
    image: str,
    execution_id: str,
    max_states: int = 100_000,
    timeout_seconds: float = 30.0,
    memory_bytes: int = 1_073_741_824,
    cpu_count: float = 1.0,
    pids_limit: int = 64,
    tmpfs_bytes: int = 67_108_864,
    output_file_bytes: int = 1_048_576,
    open_files: int = 64,
    runtime: str | None = None,
) -> dict[str, Any]:
    """Run the fixed worker in a digest-pinned, resource-constrained OCI image."""
    if not isinstance(problem, dict):
        raise ValueError("problem must be an object")
    if not isinstance(primary_record, dict) or primary_record.get("schema") != "imia.computational-experiment/1.0":
        raise ValueError("primary_record must be a retained IMIA experiment")
    if _digest(problem) != primary_record.get("problem_digest"):
        raise ValueError("primary experiment problem does not match reproduction input")
    if not isinstance(image, str) or not _PINNED_IMAGE.fullmatch(image):
        raise ValueError("image must be pinned by an immutable sha256 digest")
    if not isinstance(execution_id, str) or not execution_id.strip():
        raise ValueError("execution_id must be a non-empty string")
    if isinstance(max_states, bool) or not isinstance(max_states, int) or max_states <= 0:
        raise ValueError("max_states must be a positive integer")
    for name, value in (("memory_bytes", memory_bytes), ("pids_limit", pids_limit),
                        ("tmpfs_bytes", tmpfs_bytes), ("output_file_bytes", output_file_bytes),
                        ("open_files", open_files)):
        if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
            raise ValueError(f"{name} must be a positive integer")
    if isinstance(timeout_seconds, bool) or not isinstance(timeout_seconds, (int, float)) or timeout_seconds <= 0:
        raise ValueError("timeout_seconds must be positive")
    if isinstance(cpu_count, bool) or not isinstance(cpu_count, (int, float)) or not 0 < cpu_count <= 64:
        raise ValueError("cpu_count must be greater than 0 and at most 64")

    executable = _resolve_runtime(runtime)
    runtime_version = _runtime_version(executable, min(float(timeout_seconds), 10.0))
    limits = {
        "memory_bytes": memory_bytes, "cpu_count": float(cpu_count),
        "pids_limit": pids_limit, "tmpfs_bytes": tmpfs_bytes,
        "output_file_bytes": output_file_bytes, "open_files": open_files,
        "wall_timeout_seconds": float(timeout_seconds),
    }
    request = _canonical({
        "problem": problem, "max_states": max_states,
        "resource_limits": {
            "cpu_seconds": max(1, int(timeout_seconds)),
            "memory_bytes": memory_bytes, "output_file_bytes": output_file_bytes,
            "open_files": open_files,
        },
    }).encode("utf-8")
    base = {
        "schema": SCHEMA, "execution_id": execution_id,
        "problem_digest": _digest(problem), "request_digest": _digest_bytes(request),
        "runtime": Path(executable).name, "runtime_version": runtime_version,
        "image": image, "image_digest_pinned": True,
        "host_platform": platform.platform(), "resource_limits": limits,
        "network_policy": "NONE", "root_filesystem_read_only": True,
        "user": "65532:65532", "capabilities": "DROP_ALL",
        "no_new_privileges": True, "mounted_host_paths": ["temporary-workspace-only"],
        "container_boundary": "OCI_SAME_HOST_SHARED_KERNEL",
        "hardware_attestation": False, "separate_host": False,
        "knowledge_promoted": False, "policy_activated": False,
        "scientific_truth_established": False, "requires_human_review": True,
    }
    command = [
        executable, "run", "--rm", "--interactive",
        "--network=none", "--read-only", "--cap-drop=ALL",
        "--security-opt=no-new-privileges", "--pids-limit", str(pids_limit),
        "--memory", str(memory_bytes), "--cpus", str(cpu_count),
        "--user", "65532:65532", "--ulimit", f"fsize={output_file_bytes}:{output_file_bytes}",
        "--ulimit", f"nofile={open_files}:{open_files}",
        "--tmpfs", f"/tmp:rw,noexec,nosuid,nodev,size={tmpfs_bytes}",
        "--workdir", "/work",
    ]
    started = time.time()
    with tempfile.TemporaryDirectory(prefix="imia-container-") as workspace:
        os.chmod(workspace, 0o777)
        command.extend(["--mount", f"type=bind,src={workspace},dst=/work,rw", image,
                        "python", "-I", "-m", "imia.isolated_worker"])
        try:
            completed = subprocess.run(
                command, input=request, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                timeout=float(timeout_seconds), check=False, shell=False,
                close_fds=True,
            )
        except subprocess.TimeoutExpired as exc:
            stdout = exc.stdout or b""
            stderr = exc.stderr or b""
            if isinstance(stdout, str):
                stdout = stdout.encode("utf-8", errors="replace")
            if isinstance(stderr, str):
                stderr = stderr.encode("utf-8", errors="replace")
            return {
                **base, "status": "TIMED_OUT", "return_code": None,
                "elapsed_seconds": time.time() - started,
                "stdout": stdout.decode("utf-8", errors="replace"),
                "stderr": stderr.decode("utf-8", errors="replace"),
                "stdout_digest": _digest_bytes(stdout), "stderr_digest": _digest_bytes(stderr),
                "result": None, "result_digest": None,
                "primary_result_digest": primary_record.get("result_digest"),
                "comparison_status": "INSUFFICIENT_EVIDENCE",
            }

    stdout, stderr = completed.stdout, completed.stderr
    stdout_text = stdout.decode("utf-8", errors="replace")
    result: dict[str, Any] | None = None
    if completed.returncode != 0:
        status, comparison = "NONZERO_EXIT", "INSUFFICIENT_EVIDENCE"
    else:
        try:
            candidate = json.loads(stdout_text)
        except json.JSONDecodeError:
            status, comparison = "INVALID_OUTPUT", "INSUFFICIENT_EVIDENCE"
        else:
            if not isinstance(candidate, dict) or candidate.get("schema") != "imia.independent-backend-result.v1":
                status, comparison = "INVALID_OUTPUT", "INSUFFICIENT_EVIDENCE"
            elif candidate.get("problem_digest") != _digest(problem):
                status, comparison = "PROBLEM_DIGEST_MISMATCH", "INCOMPARABLE"
                result = candidate
            elif not isinstance(candidate.get("result_projection"), dict) or _digest(candidate["result_projection"]) != candidate.get("result_digest"):
                status, comparison = "RESULT_DIGEST_INVALID", "INSUFFICIENT_EVIDENCE"
                result = candidate
            else:
                result = candidate
                status = "COMPLETED"
                comparison = "MATCH" if candidate.get("result_digest") == primary_record.get("result_digest") else "DIVERGENCE"
    return {
        **base, "status": status, "return_code": completed.returncode,
        "elapsed_seconds": time.time() - started,
        "stdout": stdout_text, "stderr": stderr.decode("utf-8", errors="replace"),
        "stdout_digest": _digest_bytes(stdout), "stderr_digest": _digest_bytes(stderr),
        "result": result, "result_digest": result.get("result_digest") if result else None,
        "primary_result_digest": primary_record.get("result_digest"),
        "comparison_status": comparison,
    }
