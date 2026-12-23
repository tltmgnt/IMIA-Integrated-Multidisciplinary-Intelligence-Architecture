"""Worker entry point applying POSIX limits before bounded solver execution."""
from __future__ import annotations

import json
import os
import platform
import sys


def _apply_resource_limits(limits: dict[str, int]) -> dict[str, int]:
    if os.name != "posix":
        raise RuntimeError("POSIX resource limits are unavailable on this platform")
    import resource

    mapping = {
        "cpu_seconds": resource.RLIMIT_CPU,
        "memory_bytes": resource.RLIMIT_AS,
        "output_file_bytes": resource.RLIMIT_FSIZE,
        "open_files": resource.RLIMIT_NOFILE,
    }
    applied = {}
    for name, resource_id in mapping.items():
        value = limits.get(name)
        if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
            raise ValueError(f"resource limit {name} must be a positive integer")
        resource.setrlimit(resource_id, (value, value))
        applied[name] = value
    if hasattr(resource, "RLIMIT_CORE"):
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
        applied["core_file_bytes"] = 0
    return applied


def main() -> int:
    try:
        request = json.load(sys.stdin)
        if not isinstance(request, dict) or not isinstance(request.get("problem"), dict):
            raise ValueError("request must contain a problem object")
        max_states = request.get("max_states", 100_000)
        if isinstance(max_states, bool) or not isinstance(max_states, int) or max_states <= 0:
            raise ValueError("max_states must be a positive integer")
        limits = request.get("resource_limits")
        if not isinstance(limits, dict):
            raise ValueError("resource_limits must be an object")
        applied_limits = _apply_resource_limits(limits)

        from imia.independent_backend import RecursiveEnumerationBackend

        result = RecursiveEnumerationBackend().execute(
            request["problem"], max_states=max_states
        )
        result["worker_provenance"] = {
            "pid": os.getpid(),
            "python_version": platform.python_version(),
            "platform": platform.platform(),
            "applied_resource_limits": applied_limits,
            "resource_limits_enforced": True,
        }
        sys.stdout.write(json.dumps(result, sort_keys=True, separators=(",", ":"), allow_nan=False))
        sys.stdout.write("\n")
        return 0
    except Exception as exc:
        sys.stderr.write(f"{type(exc).__name__}: {exc}\n")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
