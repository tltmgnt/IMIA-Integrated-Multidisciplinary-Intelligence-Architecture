"""Capture a trusted Lean invocation as content-addressed execution artifacts.

This is not a sandbox or an authenticated attestation. Only run trusted source
in a separately isolated, pinned environment. The caller must verify the
project/toolchain identity and authenticate the resulting manifest.
"""
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
import json
import subprocess
import tempfile


def digest(data: bytes) -> str:
    return sha256(data).hexdigest()


def capture(source: bytes, *, lean_command: tuple[str, ...], project_dir: Path,
            project_digest: str, toolchain_digest: str, timeout: float = 60) -> dict:
    """Run trusted source once; retain exact input and output bytes.

    lean_command is a trusted caller-supplied command prefix (e.g. lake env lean).
    Digests identify caller-verified environment manifests, not verified here.
    Source must contain any desired dependency-export commands.
    """
    import re
    if not isinstance(source, bytes) or not source:
        raise ValueError("nonempty source bytes required")
    if not lean_command or not all(isinstance(x, str) and x for x in lean_command):
        raise ValueError("command prefix required")
    if not all(re.fullmatch(r"[0-9a-f]{64}", d) for d in
               (project_digest, toolchain_digest)):
        raise ValueError("SHA-256 environment identities required")
    if timeout <= 0:
        raise ValueError("positive timeout required")
    project_dir = Path(project_dir).resolve(strict=True)
    if not project_dir.is_dir():
        raise ValueError("project directory required")
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "Candidate.lean"
        path.write_bytes(source)
        try:
            p = subprocess.run([*lean_command, str(path)], cwd=project_dir,
                               capture_output=True, timeout=timeout, check=False)
            status = "success" if p.returncode == 0 else "failed"
            stdout, stderr, code = p.stdout, p.stderr, p.returncode
        except subprocess.TimeoutExpired as exc:
            status, stdout, stderr, code = "timeout", exc.stdout or b"", exc.stderr or b"", None
        except OSError as exc:
            status, stdout, stderr, code = "launch_error", b"", str(exc).encode(), None
    artifacts = {"source": source, "stdout": stdout, "stderr": stderr}
    manifest = {"schema": "imia.lean.execution.v1", "status": status,
                "returncode": code, "command_prefix": list(lean_command),
                "project_digest": project_digest, "toolchain_digest": toolchain_digest,
                "artifacts": {k: digest(v) for k, v in artifacts.items()}}
    encoded = json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode()
    return {"manifest": manifest, "manifest_sha256": digest(encoded),
            "artifacts": artifacts}
