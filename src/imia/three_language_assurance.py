"""Python orchestration adapter for the Rust-validated assurance manifest."""
from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any


class AssuranceVerificationError(RuntimeError):
    """Raised when the Rust assurance-contract verifier rejects a manifest."""


def verify_manifest(
    manifest_path: str | Path,
    verifier: str | Path = "verify-three-language-assurance",
) -> dict[str, Any]:
    """Delegate validation to Rust; missing executables and invalid receipts fail closed."""
    command = (str(verifier), str(manifest_path))
    completed = subprocess.run(
        command,
        check=False,
        capture_output=True,
        text=True,
    )
    if completed.returncode != 0:
        detail = completed.stderr.strip() or completed.stdout.strip() or "unknown verifier failure"
        raise AssuranceVerificationError(detail)
    try:
        receipt = json.loads(completed.stdout)
    except json.JSONDecodeError as error:
        raise AssuranceVerificationError("Rust verifier returned invalid JSON") from error
    if receipt.get("schema") != "imia.three_language_assurance.v1" or receipt.get("valid") is not True:
        raise AssuranceVerificationError("Rust verifier returned an invalid assurance receipt")
    return receipt
