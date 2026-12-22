"""Independent integrity checks for captured Lean execution artifacts.

Integrity is not authenticity. The caller must obtain expected identities from
an independent trusted source and authenticate the manifest separately.
"""
import json
import re
from .lean_execution_capture import digest


def replay_capture(capture: dict, *, source_digest: str, project_digest: str,
                   toolchain_digest: str, manifest_digest: str) -> dict:
    """Fail closed on malformed, altered or mismatched capture data."""
    errors = []
    expected = (source_digest, project_digest, toolchain_digest, manifest_digest)
    if not all(isinstance(x, str) and re.fullmatch(r"[0-9a-f]{64}", x) for x in expected):
        return {"accepted": False, "errors": ("invalid expected digest",)}
    try:
        m = capture["manifest"]
        a = capture["artifacts"]
        if set(a) != {"source", "stdout", "stderr"} or set(m["artifacts"]) != set(a):
            raise ValueError("artifact set mismatch")
        if m["schema"] != "imia.lean.execution.v1":
            raise ValueError("unknown schema")
        encoded = json.dumps(m, sort_keys=True, separators=(",", ":")).encode()
        if digest(encoded) != manifest_digest or capture["manifest_sha256"] != manifest_digest:
            errors.append("manifest mismatch")
        for key, value in a.items():
            if not isinstance(value, bytes) or digest(value) != m["artifacts"][key]:
                errors.append("artifact mismatch: " + key)
        if m["artifacts"]["source"] != source_digest:
            errors.append("source mismatch")
        if m["project_digest"] != project_digest or m["toolchain_digest"] != toolchain_digest:
            errors.append("environment mismatch")
        if m["status"] != "success" or type(m["returncode"]) is not int or m["returncode"] != 0:
            errors.append("execution unsuccessful")
    except (KeyError, TypeError, ValueError):
        errors.append("malformed capture")
    return {"accepted": not errors, "errors": tuple(errors),
            "proof_validity": "NOT_ASSESSED", "authentication": "NOT_ASSESSED"}
