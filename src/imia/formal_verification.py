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


def register_formal_check(
    registry,
    claim_id: str,
    record: dict[str, object],
    *,
    evidence_id: str,
):
    """Attach a formal-check record to a claim without changing its claim state.

    Failed and not-run checks are retained as evidence too. A passing compiler
    result never promotes a claim; TECT-X review remains a separate operation.
    """
    from imia.proof_registry import FormalCheckEvidence, ProofRegistry, Claim

    if not isinstance(registry, ProofRegistry):
        raise TypeError("registry must be a ProofRegistry")
    errors = registry.validate()
    if errors:
        raise ValueError("proof registry must validate: " + "; ".join(errors))
    if not isinstance(evidence_id, str) or not evidence_id.strip():
        raise ValueError("evidence_id must be a non-empty string")
    if any(item.id == evidence_id for item in registry.formal_checks):
        raise ValueError(f"duplicate formal-check evidence id: {evidence_id}")
    claims = [item for item in registry.claims if item.id == claim_id]
    if len(claims) != 1:
        raise KeyError(f"unknown claim: {claim_id}")

    try:
        theorem_name = record["theorem_name"]
        artifact = record["proof_artifact"]
        execution = record["execution"]
        artifact_hash = artifact["sha256"]
        status = execution["formal_check_status"]
    except (KeyError, TypeError) as error:
        raise ValueError("record is missing required formal-check fields") from error

    if not isinstance(theorem_name, str) or not theorem_name.strip():
        raise ValueError("record theorem_name must be non-empty")
    if not isinstance(artifact_hash, str) or len(artifact_hash) != 64 or any(
        char not in "0123456789abcdef" for char in artifact_hash.lower()
    ):
        raise ValueError("record proof artifact SHA-256 is invalid")
    if status not in {
        "FORMAL_CHECK_PASSED", "FORMAL_CHECK_FAILED", "FORMAL_CHECK_NOT_RUN"
    }:
        raise ValueError("record formal_check_status is invalid")

    formal_evidence = FormalCheckEvidence(
        id=evidence_id,
        claim_id=claim_id,
        theorem_name=theorem_name,
        formal_check_status=status,
        artifact_sha256=artifact_hash,
        record=record,
    )
    revised_claims = []
    for claim in registry.claims:
        if claim.id == claim_id:
            revised_claims.append(
                Claim(
                    id=claim.id,
                    statement=claim.statement,
                    status=claim.status,
                    evidence_ids=tuple(dict.fromkeys(claim.evidence_ids + (evidence_id,))),
                    provenance=claim.provenance + (f"formal-check:{evidence_id}",),
                )
            )
        else:
            revised_claims.append(claim)
    return ProofRegistry(
        claims=revised_claims,
        assumptions=list(registry.assumptions),
        dependencies=list(registry.dependencies),
        formal_checks=registry.formal_checks + [formal_evidence],
        traceability_reviews=list(registry.traceability_reviews),
        axiom_audits=list(registry.axiom_audits),
        independent_reproductions=list(registry.independent_reproductions),
        kernel_consensus=list(registry.kernel_consensus),
        adversarial_challenges=list(registry.adversarial_challenges),
        counterexample_searches=list(registry.counterexample_searches),
        counterexample_minimizations=list(registry.counterexample_minimizations),
        conjecture_refinements=list(registry.conjecture_refinements),
        invariant_discoveries=list(registry.invariant_discoveries),
        conjecture_competitions=list(registry.conjecture_competitions),
        theory_syntheses=list(registry.theory_syntheses),
    )
