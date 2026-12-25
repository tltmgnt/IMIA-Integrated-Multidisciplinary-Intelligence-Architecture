"""Content-addressed runtime and dependency-lock environment snapshots.

Snapshots describe a caller-observed environment. They do not attest that the
host is trusted, dependencies were installed from those locks, or execution
occurred inside an isolated environment.
"""
from __future__ import annotations

import hashlib
import json
import os
import platform
import sys
from collections.abc import Mapping
from pathlib import Path
from typing import Any

ENVIRONMENT_SCHEMA = "imia.w26-17-environment-snapshot.v1"


class EnvironmentSnapshotError(ValueError):
    """Raised when an environment snapshot cannot be captured or verified."""


def _canonical_bytes(value: Any) -> bytes:
    try:
        return json.dumps(value, sort_keys=True, separators=(",", ":"),
                          ensure_ascii=False, allow_nan=False).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise EnvironmentSnapshotError(f"value is not canonical JSON: {exc}") from exc


def _sha256(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def _digest(value: Any) -> str:
    return _sha256(_canonical_bytes(value))


def _lock_artifact_manifest(lock_artifacts: Mapping[str, bytes]) -> dict[str, dict[str, Any]]:
    if not isinstance(lock_artifacts, Mapping) or not lock_artifacts:
        raise EnvironmentSnapshotError("lock_artifacts must be a non-empty mapping")
    manifest: dict[str, dict[str, Any]] = {}
    for name, content in sorted(lock_artifacts.items()):
        if not isinstance(name, str) or not name.strip():
            raise EnvironmentSnapshotError("lock artifact names must be non-empty strings")
        if name in manifest:
            raise EnvironmentSnapshotError(f"duplicate lock artifact name: {name}")
        if not isinstance(content, bytes):
            raise EnvironmentSnapshotError(f"lock artifact {name!r} must be bytes")
        manifest[name] = {"byte_count": len(content), "sha256": _sha256(content)}
    return manifest


def capture_environment_snapshot(
    *,
    executable_path: str,
    lock_artifacts: Mapping[str, bytes],
    declared_platform: Mapping[str, str] | None = None,
) -> dict[str, Any]:
    """Capture process-observed runtime identity and exact lock-artifact bytes."""
    if not isinstance(executable_path, str) or not executable_path:
        raise EnvironmentSnapshotError("executable_path must be a non-empty absolute path")
    executable = Path(executable_path)
    if not executable.is_absolute():
        raise EnvironmentSnapshotError("executable_path must be absolute")
    try:
        resolved = executable.resolve(strict=True)
        if not resolved.is_file():
            raise EnvironmentSnapshotError("executable_path must identify a regular file")
        executable_bytes = resolved.read_bytes()
    except OSError as exc:
        raise EnvironmentSnapshotError(f"cannot read executable: {exc}") from exc
    if declared_platform is not None:
        if not isinstance(declared_platform, Mapping) or any(
            not isinstance(key, str) or not key.strip() or not isinstance(value, str)
            for key, value in declared_platform.items()
        ):
            raise EnvironmentSnapshotError("declared_platform must map non-empty strings to strings")
        declared = dict(sorted(declared_platform.items()))
    else:
        declared = {}
    payload: dict[str, Any] = {
        "schema": ENVIRONMENT_SCHEMA,
        "runtime": {
            "python_version": platform.python_version(),
            "python_implementation": platform.python_implementation(),
            "implementation_name": sys.implementation.name,
            "implementation_cache_tag": sys.implementation.cache_tag,
            "os_name": os.name,
            "system": platform.system(),
            "release": platform.release(),
            "machine": platform.machine(),
            "executable_path": str(resolved),
            "executable_byte_count": len(executable_bytes),
            "executable_sha256": _sha256(executable_bytes),
        },
        "lock_artifacts": _lock_artifact_manifest(lock_artifacts),
        "declared_platform": declared,
        "environment_authenticated": False,
        "dependency_installation_verified": False,
        "host_identity_authenticated": False,
        "isolation_verified": False,
    }
    payload["snapshot_sha256"] = _digest(payload)
    return payload


def verify_environment_snapshot(
    *,
    snapshot: Mapping[str, Any],
    executable_path: str,
    lock_artifacts: Mapping[str, bytes],
    declared_platform: Mapping[str, str] | None = None,
) -> dict[str, Any]:
    """Re-capture the current environment and compare exact snapshot data."""
    if not isinstance(snapshot, Mapping):
        return {"valid": False, "errors": ["snapshot must be a mapping"]}
    claimed = snapshot.get("snapshot_sha256")
    payload = dict(snapshot)
    payload.pop("snapshot_sha256", None)
    try:
        actual_digest = _digest(payload)
        current = capture_environment_snapshot(
            executable_path=executable_path,
            lock_artifacts=lock_artifacts,
            declared_platform=declared_platform,
        )
    except EnvironmentSnapshotError as exc:
        return {"valid": False, "errors": [str(exc)]}
    errors: list[str] = []
    if claimed != actual_digest:
        errors.append("environment snapshot digest mismatch")
    if dict(snapshot) != current:
        errors.append("current environment does not match captured snapshot")
    return {
        "valid": not errors,
        "errors": errors,
        "snapshot_sha256": actual_digest,
        "environment_authenticated": False,
        "dependency_installation_verified": False,
        "host_identity_authenticated": False,
        "isolation_verified": False,
    }
