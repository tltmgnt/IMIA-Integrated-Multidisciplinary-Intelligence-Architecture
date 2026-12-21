"""Evidence records for externally compiled Lean formalizations.

A successful Lean build checks an encoded declaration under its toolchain,
imports, and axioms. This module records that result; it does not certify that
the encoded statement matches an intended scientific claim.
"""
from __future__ import annotations

from hashlib import sha256
from pathlib import Path
from typing import Iterable, Literal

CompilerResult = Literal["success", "failure", "not_run"]


def create_formal_check_record(
    proof_path: str | Path,
    *,
    theorem_name: str,
    theorem_statement: str,
    lean_version: str,
    mathlib_revision: str,
    imports: Iterable[str],
    axioms: Iterable[str],
    compiler_result: CompilerResult,
    build_command: str = "lake build",
    repository_commit: str | None = None,
) -> dict[str, object]:
    """Create a deterministic, JSON-serializable record for a Lean proof file.

    The file is hashed as bytes. No shell command is executed and no proof is
    inferred from the record. A successful compiler result is deliberately
    labeled as a formal-check result, not as acceptance of the scientific claim.
    """
    path = Path(proof_path)
    if not path.is_file():
        raise FileNotFoundError(f"proof artifact does not exist: {path}")
    required = {
        "theorem_name": theorem_name,
        "theorem_statement": theorem_statement,
        "lean_version": lean_version,
        "mathlib_revision": mathlib_revision,
        "build_command": build_command,
    }
    for field, value in required.items():
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{field} must be a non-empty string")
    if compiler_result not in {"success", "failure", "not_run"}:
        raise ValueError("compiler_result must be success, failure, or not_run")
    if repository_commit is not None and not repository_commit.strip():
        raise ValueError("repository_commit must be non-empty when supplied")

    artifact = path.read_bytes()
    result_status = {
        "success": "FORMAL_CHECK_PASSED",
        "failure": "FORMAL_CHECK_FAILED",
        "not_run": "FORMAL_CHECK_NOT_RUN",
    }[compiler_result]
    return {
        "schema_version": "1.0",
        "verification_kind": "lean_kernel_compilation",
        "theorem_name": theorem_name,
        "theorem_statement": theorem_statement,
        "proof_artifact": {
            "path": path.as_posix(),
            "sha256": sha256(artifact).hexdigest(),
            "size_bytes": len(artifact),
        },
        "toolchain": {
            "lean_version": lean_version,
            "mathlib_revision": mathlib_revision,
            "imports": sorted(set(imports)),
            "declared_axioms": sorted(set(axioms)),
        },
        "execution": {
            "build_command": build_command,
            "compiler_result": compiler_result,
            "formal_check_status": result_status,
            "repository_commit": repository_commit,
        },
        "assurance_boundary": {
            "statement_fidelity_review_required": True,
            "axiom_review_required": True,
            "independent_review_required": True,
            "mathematical_claim_accepted": False,
            "tect_x_automatic_promotion": False,
        },
    }
