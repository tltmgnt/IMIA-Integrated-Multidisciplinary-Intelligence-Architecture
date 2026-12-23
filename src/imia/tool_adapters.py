"""Typed, digest-pinned OCI tool adapters for bounded research actions.

The adapter runs a JSON-in/JSON-out tool in a same-host OCI container. The
container runtime/daemon and host kernel remain trusted; this is not a VM.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import json
import math
import platform
import re
import shutil
import subprocess
import time
from hashlib import sha256
from typing import Any, Mapping

SCHEMA = "imia.typed-tool-adapter.v1"
OUTPUT_SCHEMA = "imia.tool-adapter-output.v1"
_PINNED_IMAGE = re.compile(r"^[^\s@]+@sha256:[0-9a-f]{64}$")
_ENV_NAME = re.compile(r"^[A-Z][A-Z0-9_]{0,63}$")
_RUNTIME_NAMES = ("docker", "podman")
ALLOWED_PERMISSIONS = frozenset({
    "network", "sensitive", "irreversible", "physical_world",
})


def _canonical(value: Any) -> bytes:
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"),
        ensure_ascii=False, allow_nan=False,
    ).encode("utf-8")


def _digest(value: bytes) -> str:
    return sha256(value).hexdigest()


def _resolve_runtime(runtime: str | None) -> str:
    if runtime is not None and runtime not in _RUNTIME_NAMES:
        raise ValueError("runtime must be docker or podman")
    names = (runtime,) if runtime else _RUNTIME_NAMES
    for name in names:
        resolved = shutil.which(name)
        if resolved:
            return resolved
    raise RuntimeError("no supported OCI runtime found; tool execution fails closed")


@dataclass(frozen=True)
class ToolAdapterSpec:
    action: str
    adapter_id: str
    version: str
    image: str
    command: tuple[str, ...] = ()
    permissions: frozenset[str] = field(default_factory=frozenset)
    environment: Mapping[str, str] = field(default_factory=dict)
    timeout_seconds: float = 30.0
    memory_bytes: int = 536_870_912
    cpu_count: float = 1.0
    pids_limit: int = 32
    tmpfs_bytes: int = 33_554_432
    max_output_bytes: int = 1_048_576
    runtime: str | None = None

    def validate(self) -> list[str]:
        errors = []
        from imia.open_research_policy import EXPLORATORY_ACTIONS
        if not isinstance(self.action, str) or self.action not in EXPLORATORY_ACTIONS:
            errors.append("action must be a registered exploratory action")
        for name, value in (("adapter_id", self.adapter_id), ("version", self.version)):
            if not isinstance(value, str) or not value.strip():
                errors.append(f"{name} must be a non-empty string")
        if not isinstance(self.image, str) or not _PINNED_IMAGE.fullmatch(self.image):
            errors.append("image must be pinned by an immutable sha256 digest")
        if (not isinstance(self.command, tuple)
                or any(not isinstance(part, str) or not part for part in self.command)):
            errors.append("command must be a tuple of non-empty strings")
        if not isinstance(self.permissions, frozenset) or not self.permissions.issubset(ALLOWED_PERMISSIONS):
            errors.append("permissions contain an unsupported capability")
        if not isinstance(self.environment, Mapping):
            errors.append("environment must be a mapping")
        else:
            for key, value in self.environment.items():
                if (not isinstance(key, str) or not _ENV_NAME.fullmatch(key)
                        or key.startswith(("LD_", "DYLD_", "DOCKER_", "CONTAINER_"))
                        or key in {"PATH", "HOME", "PYTHONPATH", "PYTHONHOME"}
                        or not isinstance(value, str) or "\x00" in value):
                    errors.append("environment must contain safe, explicit TOOL_* variables")
                    break
                if not key.startswith("TOOL_"):
                    errors.append("environment variable names must use the TOOL_ prefix")
                    break
        if (isinstance(self.timeout_seconds, bool)
                or not isinstance(self.timeout_seconds, (int, float))
                or not math.isfinite(self.timeout_seconds) or self.timeout_seconds <= 0):
            errors.append("timeout_seconds must be finite and positive")
        for name in ("memory_bytes", "pids_limit", "tmpfs_bytes", "max_output_bytes"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
                errors.append(f"{name} must be a positive integer")
        if (isinstance(self.cpu_count, bool) or not isinstance(self.cpu_count, (int, float))
                or not math.isfinite(self.cpu_count) or not 0 < self.cpu_count <= 64):
            errors.append("cpu_count must be greater than zero and at most 64")
        if self.runtime is not None and self.runtime not in _RUNTIME_NAMES:
            errors.append("runtime must be docker or podman")
        return errors


@dataclass(frozen=True)
class ToolExecutionResult:
    status: str
    output: Any
    provenance: dict[str, Any]


def execute_tool_adapter(
    spec: ToolAdapterSpec,
    request: dict[str, Any],
    *,
    replay_expected_digest: str | None = None,
) -> ToolExecutionResult:
    """Execute one JSON request in a pinned, constrained OCI tool container.

    A replay compares output digests for the same adapter identity/version and
    request. It is a same-host computational replay, not independent reproduction.
    """
    errors = spec.validate()
    if errors:
        raise ValueError("; ".join(errors))
    if not isinstance(request, dict):
        raise ValueError("request must be a JSON object")
    request_bytes = _canonical(request)
    request_digest = _digest(request_bytes)
    executable = _resolve_runtime(spec.runtime)
    version_result = subprocess.run(
        [executable, "version", "--format", "{{.Client.Version}}"],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        timeout=min(float(spec.timeout_seconds), 10.0),
        check=False, shell=False, close_fds=True,
    )
    if version_result.returncode != 0:
        raise RuntimeError("container runtime version check failed")
    runtime_version = version_result.stdout.decode("utf-8", errors="replace").strip()
    if not runtime_version:
        raise RuntimeError("container runtime returned an empty version")

    network = "bridge" if "network" in spec.permissions else "none"
    command = [
        executable, "run", "--rm", "--interactive",
        f"--network={network}", "--read-only", "--cap-drop=ALL",
        "--security-opt=no-new-privileges", "--pids-limit", str(spec.pids_limit),
        "--memory", str(spec.memory_bytes), "--cpus", str(spec.cpu_count),
        "--user", "65532:65532",
        "--ulimit", "nofile=64:64",
        "--tmpfs", f"/tmp:rw,noexec,nosuid,nodev,size={spec.tmpfs_bytes}",
    ]
    for key, value in sorted(spec.environment.items()):
        command.extend(["--env", f"{key}={value}"])
    command.append(spec.image)
    command.extend(spec.command)

    base_provenance = {
        "schema": SCHEMA,
        "adapter_id": spec.adapter_id,
        "adapter_version": spec.version,
        "action": spec.action,
        "request_digest": request_digest,
        "image": spec.image,
        "runtime": executable.rsplit("/", 1)[-1],
        "runtime_version": runtime_version,
        "host_platform": platform.platform(),
        "permissions": sorted(spec.permissions),
        "environment_names": sorted(spec.environment),
        "timeout_seconds": float(spec.timeout_seconds),
        "resource_limits": {
            "memory_bytes": spec.memory_bytes, "cpu_count": float(spec.cpu_count),
            "pids_limit": spec.pids_limit, "tmpfs_bytes": spec.tmpfs_bytes,
            "max_output_bytes": spec.max_output_bytes,
        },
        "network_policy": network.upper(),
        "root_filesystem_read_only": True,
        "user": "65532:65532",
        "capabilities": "DROP_ALL",
        "no_new_privileges": True,
        "execution_boundary": "OCI_SAME_HOST_SHARED_KERNEL",
        "independent_reproduction": False,
        "knowledge_promoted": False,
        "scientific_truth_established": False,
    }
    started = time.monotonic()
    try:
        completed = subprocess.run(
            command, input=request_bytes, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, timeout=float(spec.timeout_seconds),
            check=False, shell=False, close_fds=True,
        )
    except subprocess.TimeoutExpired as exc:
        stdout = exc.stdout or b""
        stderr = exc.stderr or b""
        if isinstance(stdout, str):
            stdout = stdout.encode("utf-8", errors="replace")
        if isinstance(stderr, str):
            stderr = stderr.encode("utf-8", errors="replace")
        provenance = {
            **base_provenance, "status": "TIMED_OUT",
            "elapsed_seconds": time.monotonic() - started,
            "stdout_digest": _digest(stdout), "stderr_digest": _digest(stderr),
            "output_digest": None, "replay_comparison": "NOT_COMPARED",
        }
        return ToolExecutionResult("TIMED_OUT", None, provenance)

    stdout, stderr = completed.stdout, completed.stderr
    elapsed = time.monotonic() - started
    if len(stdout) > spec.max_output_bytes or len(stderr) > spec.max_output_bytes:
        status, output = "OUTPUT_LIMIT_EXCEEDED", None
    elif completed.returncode != 0:
        status, output = "NONZERO_EXIT", None
    else:
        try:
            envelope = json.loads(stdout.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            status, output = "INVALID_OUTPUT", None
        else:
            if not isinstance(envelope, dict) or envelope.get("schema") != OUTPUT_SCHEMA or "output" not in envelope:
                status, output = "INVALID_OUTPUT", None
            else:
                try:
                    output = json.loads(_canonical(envelope["output"]))
                except (TypeError, ValueError):
                    status, output = "INVALID_OUTPUT", None
                else:
                    status = "COMPLETED"
    output_digest = _digest(_canonical(output)) if status == "COMPLETED" else None
    replay_comparison = "NOT_COMPARED"
    if replay_expected_digest is not None and status == "COMPLETED":
        replay_comparison = (
            "REPLAY_MATCH" if output_digest == replay_expected_digest
            else "REPLAY_DIVERGENCE"
        )
    provenance = {
        **base_provenance, "status": status, "return_code": completed.returncode,
        "elapsed_seconds": elapsed, "stdout_digest": _digest(stdout),
        "stderr_digest": _digest(stderr), "output_digest": output_digest,
        "replay_comparison": replay_comparison,
    }
    return ToolExecutionResult(status, output, provenance)
