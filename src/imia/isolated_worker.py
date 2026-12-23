"""JSON-lines worker entry point for process-isolated bounded enumeration."""
from __future__ import annotations

import json
import sys
import os
import platform

from imia.independent_backend import RecursiveEnumerationBackend


def main() -> int:
    try:
        request = json.load(sys.stdin)
        if not isinstance(request, dict) or not isinstance(request.get("problem"), dict):
            raise ValueError("request must contain a problem object")
        max_states = request.get("max_states", 100_000)
        if isinstance(max_states, bool) or not isinstance(max_states, int) or max_states <= 0:
            raise ValueError("max_states must be a positive integer")
        result = RecursiveEnumerationBackend().execute(
            request["problem"], max_states=max_states
        )
        result["worker_provenance"] = {
            "pid": os.getpid(),
            "python_version": platform.python_version(),
            "platform": platform.platform(),
        }
        sys.stdout.write(json.dumps(result, sort_keys=True, separators=(",", ":"), allow_nan=False))
        sys.stdout.write("\\n")
        return 0
    except Exception as exc:
        sys.stderr.write(f"{type(exc).__name__}: {exc}\\n")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
