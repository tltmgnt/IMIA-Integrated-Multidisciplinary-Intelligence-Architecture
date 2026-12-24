"""Docker-backed verifier runner with fail-closed sandbox settings.

This runner creates a constrained container execution. It does not prove that
the Docker host is independently administered or that the verifier identity
corresponds to a real person. Use a separately provisioned runner host and
independently enrolled signing key for an independent-verification claim.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Sequence

from .independent_verifier_receipt import SCHEMA, canonical_receipt_bytes

_IMAGE_DIGEST = re.compile(r"^.+@sha256:[0-9a-f]{64}$")
_SHA256 = re.compile(r"^[0-9a-f]{64}$")


class VerifierRunnerError(RuntimeError):
    """Raised when the verifier cannot be executed under the required policy."""


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def hash_source_tree(source_dir: str | Path) -> str:
    """Hash a source tree deterministically; reject symlinks and special files."""
    root = Path(source_dir).resolve(strict=True)
    if not root.is_dir():
        raise VerifierRunnerError("source_dir must be a directory")
    digest = hashlib.sha256()
    files = sorted(root.rglob("*"), key=lambda p: p.relative_to(root).as_posix())
    for path in files:
        if path.is_symlink():
            raise VerifierRunnerError(f"symlinks are not permitted in verifier source: {path}")
        if path.is_dir():
            continue
        if not path.is_file():
            raise VerifierRunnerError(f"special files are not permitted: {path}")
        relative = path.relative_to(root).as_posix().encode("utf-8")
        digest.update(len(relative).to_bytes(8, "big"))
        digest.update(relative)
        content = path.read_bytes()
        digest.update(len(content).to_bytes(8, "big"))
        digest.update(content)
    return digest.hexdigest()


def run_docker_verifier(
    *,
    source_dir: str | Path,
    command: Sequence[str],
    image: str,
    run_id: str,
    theorem_digest: str,
    verifier_id: str,
    verifier_key_id: str,
    implementation_id: str,
    environment_id: str,
    toolchain: str,
    dependency_lock: str | Path,
    method: str,
    method_difference: str,
    private_key_raw: bytes,
    timeout_seconds: int = 600,
    docker_binary: str = "docker",
) -> dict:
    """Execute a verifier in a pinned, network-disabled Docker container and sign its receipt.

    The caller is responsible for provisioning Docker on a distinct verifier
    host, managing key custody, and validating the resulting receipt against
    the primary campaign record. The container is deliberately ephemeral.
    """
    if not isinstance(command, (list, tuple)) or not command or any(
        not isinstance(part, str) or not part.strip() for part in command
    ):
        raise VerifierRunnerError("command must be a nonempty argument vector")
    if not _IMAGE_DIGEST.fullmatch(image):
        raise VerifierRunnerError("image must be pinned by immutable sha256 digest")
    if not _SHA256.fullmatch(theorem_digest):
        raise VerifierRunnerError("theorem_digest must be lowercase SHA-256")
    if not isinstance(private_key_raw, bytes) or len(private_key_raw) != 32:
        raise VerifierRunnerError("private_key_raw must be a 32-byte Ed25519 private key")
    if type(timeout_seconds) is not int or not 1 <= timeout_seconds <= 3600:
        raise VerifierRunnerError("timeout_seconds must be an integer from 1 to 3600")
    for name, value in {
        "run_id": run_id, "verifier_id": verifier_id, "verifier_key_id": verifier_key_id,
        "implementation_id": implementation_id, "environment_id": environment_id,
        "toolchain": toolchain, "method": method, "method_difference": method_difference,
    }.items():
        if not isinstance(value, str) or not value.strip():
            raise VerifierRunnerError(f"{name} must be a nonempty string")
    if method == method_difference:
        raise VerifierRunnerError("method_difference must differ from method")

    source = Path(source_dir).resolve(strict=True)
    candidate_digest = hash_source_tree(source)
    lock = Path(dependency_lock).resolve(strict=True)
    if not lock.is_file():
        raise VerifierRunnerError("dependency_lock must be a regular file")
    dependency_digest = _sha256(lock.read_bytes())

    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    private_key = Ed25519PrivateKey.from_private_bytes(private_key_raw)

    docker_command = [
        docker_binary, "run", "--rm", "--pull=never",
        "--network=none", "--read-only", "--cap-drop=ALL",
        "--security-opt=no-new-privileges:true", "--pids-limit=128",
        "--memory=2g", "--cpus=2",
        "--tmpfs=/tmp:rw,noexec,nosuid,nodev,size=256m",
        "--mount", f"type=bind,src={source},dst=/workspace,readonly",
        "--workdir=/workspace", image, *command,
    ]
    started = datetime.now(timezone.utc)
    try:
        completed = subprocess.run(
            docker_command, check=False, capture_output=True, timeout=timeout_seconds,
            env={"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "LANG": "C.UTF-8"},
        )
        exit_code = completed.returncode
        stdout = completed.stdout or b""
        stderr = completed.stderr or b""
    except subprocess.TimeoutExpired as exc:
        raise VerifierRunnerError(f"verifier timed out after {timeout_seconds} seconds") from exc
    except OSError as exc:
        raise VerifierRunnerError(f"could not start Docker verifier: {exc}") from exc
    finished = datetime.now(timezone.utc)
    output_record = {
        "exit_code": exit_code,
        "stdout_sha256": _sha256(stdout),
        "stderr_sha256": _sha256(stderr),
        "stdout_bytes": len(stdout),
        "stderr_bytes": len(stderr),
    }
    output_digest = _sha256(json.dumps(
        output_record, sort_keys=True, separators=(",", ":")
    ).encode("utf-8"))
    receipt = {
        "schema": SCHEMA,
        "receipt_id": str(uuid.uuid4()),
        "run_id": run_id,
        "candidate_digest": candidate_digest,
        "theorem_digest": theorem_digest,
        "output_digest": output_digest,
        "verifier_id": verifier_id,
        "verifier_key_id": verifier_key_id,
        "implementation_id": implementation_id,
        "environment_id": environment_id,
        "toolchain": toolchain,
        "dependency_digest": dependency_digest,
        "command": list(command),
        "method": method,
        "method_difference": method_difference,
        "started_at": started.isoformat(),
        "completed_at": finished.isoformat(),
        "exit_code": exit_code,
        "outcome": "SUCCESS" if exit_code == 0 else "FAILED",
        "runner": {
            "backend": "docker",
            "image": image,
            "network_disabled": True,
            "read_only_root": True,
            "capabilities_dropped": "ALL",
            "no_new_privileges": True,
            "pids_limit": 128,
            "memory_limit": "2g",
            "cpu_limit": 2,
            "output": output_record,
        },
    }
    import base64
    receipt["signature"] = base64.b64encode(
        private_key.sign(canonical_receipt_bytes(receipt))
    ).decode("ascii")
    return {
        "receipt": receipt,
        "stdout": stdout.decode("utf-8", errors="replace"),
        "stderr": stderr.decode("utf-8", errors="replace"),
        "runner_execution_observed": True,
        "independent_host_attested": False,
        "theorem_verified": False,
        "solution_claim": False,
        "limitations": [
            "The verifier command was observed by this runner process inside a constrained Docker container.",
            "Docker container isolation is not equivalent to a separately administered host.",
            "Host identity, Docker daemon integrity, key custody, and verifier identity require external governance.",
            "A successful verifier process does not establish mathematical correctness or theorem resolution.",
        ],
    }
