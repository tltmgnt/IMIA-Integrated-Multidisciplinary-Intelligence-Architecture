"""Milestone 21: statement-fidelity review and Lean axiom assurance.

This module deliberately separates compiler success from theorem-to-claim
traceability. Semantic equivalence is a human-reviewed attestation, never an
automatic string-similarity or language-model conclusion.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import tempfile
from hashlib import sha256
from pathlib import Path
from typing import Any, Iterable, Mapping

from imia.proof_registry import AxiomAuditEvidence, ProofRegistry, TheoremClaimTraceability

_THEOREM_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_'.]*(?:\.[A-Za-z_][A-Za-z0-9_'.]*)*$")
_AXIOM_LINE = re.compile(r"depends on axioms:\s*\[([^]]*)\]")


def _digest(value: Any) -> str:
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                             ensure_ascii=False, allow_nan=False).encode("utf-8")).hexdigest()


def _file_digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def audit_lean_axioms(
    proof_path: str | Path,
    *,
    theorem_name: str,
    lean: str = "lean",
    timeout: float = 30.0,
) -> dict[str, Any]:
    """Ask Lean itself for the transitive axioms of a theorem via '#print axioms'.

    The original file is copied to a temporary sibling with the query appended,
    preserving its imports and local declarations. This is not sandboxed.
    """
    if not 0 < timeout <= 300:
        raise ValueError("timeout must be in (0, 300]")
    if not isinstance(theorem_name, str) or not _THEOREM_NAME.fullmatch(theorem_name):
        raise ValueError("theorem_name must be a qualified Lean identifier")
    path = Path(proof_path).expanduser().resolve()
    if not path.is_file():
        raise FileNotFoundError(f"proof artifact does not exist: {path}")
    source = path.read_bytes()
    try:
        source_text = source.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError("Lean source must be UTF-8") from exc
    if re.search(r"\b(?:sorry|admit|admitted)\b", source_text):
        raise ValueError("unresolved proof placeholder detected; axiom audit refused")
    executable = shutil.which(lean)
    if not executable:
        return {
            "status": "AXIOM_AUDIT_NOT_RUN",
            "reason": "LEAN_TOOLCHAIN_UNAVAILABLE",
            "theorem_name": theorem_name,
            "source_sha256": sha256(source).hexdigest(),
            "axioms": [],
            "axiom_set_complete": False,
        }

    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb", suffix=".lean", prefix="IMIA_AxiomAudit_",
            dir=path.parent, delete=False
        ) as handle:
            temp_path = Path(handle.name)
            handle.write(source)
            handle.write(f"\n#print axioms {theorem_name}\n".encode("utf-8"))
        completed = subprocess.run(
            [str(Path(executable).resolve()), str(temp_path)],
            cwd=str(path.parent), capture_output=True, text=True,
            timeout=timeout, check=False,
        )
        output = (completed.stdout + "\n" + completed.stderr)[:32768]
        if completed.returncode != 0:
            status = "AXIOM_AUDIT_FAILED"
            axioms: list[str] = []
            complete = False
        else:
            matches = _AXIOM_LINE.findall(output)
            no_axioms = "does not depend on any axioms" in output.lower()
            if matches:
                axioms = sorted({item.strip() for match in matches
                                 for item in match.split(",") if item.strip()})
                status, complete = "AXIOM_AUDIT_COMPLETE", True
            elif no_axioms:
                axioms = []
                status, complete = "AXIOM_AUDIT_COMPLETE", True
            else:
                axioms = []
                status, complete = "AXIOM_AUDIT_UNPARSED", False
        result = {
            "schema_version": "1.0",
            "status": status,
            "theorem_name": theorem_name,
            "source_path": str(path),
            "source_sha256": sha256(source).hexdigest(),
            "lean_executable": str(Path(executable).resolve()),
            "exit_code": completed.returncode,
            "stdout": completed.stdout[:16384],
            "stderr": completed.stderr[:16384],
            "axioms": axioms,
            "axiom_set_complete": complete,
            "limitations": [
                "Axiom enumeration is for the named declaration in this Lean environment.",
                "This does not establish theorem-to-claim statement fidelity.",
                "Lean execution is not sandboxed by this module.",
            ],
        }
    except subprocess.TimeoutExpired:
        result = {
            "schema_version": "1.0", "status": "AXIOM_AUDIT_TIMEOUT",
            "theorem_name": theorem_name, "source_path": str(path),
            "source_sha256": sha256(source).hexdigest(), "axioms": [],
            "axiom_set_complete": False, "timeout_seconds": timeout,
        }
    except OSError as exc:
        result = {
            "schema_version": "1.0", "status": "AXIOM_AUDIT_EXECUTION_ERROR",
            "theorem_name": theorem_name, "source_path": str(path),
            "source_sha256": sha256(source).hexdigest(), "axioms": [],
            "axiom_set_complete": False, "error": type(exc).__name__,
        }
    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)
    result["audit_sha256"] = _digest(result)
    return result


def classify_axiom_policy(
    audit: Mapping[str, Any],
    *,
    reviewed_allowlist: Iterable[str] = (),
) -> dict[str, Any]:
    """Compare observed axioms to a reviewer-maintained allowlist; never certify safety."""
    allowed = sorted(set(reviewed_allowlist))
    observed = sorted(set(audit.get("axioms", [])))
    complete = audit.get("status") == "AXIOM_AUDIT_COMPLETE" and audit.get("axiom_set_complete") is True
    unexpected = sorted(set(observed) - set(allowed))
    if not complete:
        status = "AXIOM_SET_UNKNOWN"
    elif unexpected:
        status = "UNREVIEWED_AXIOMS_PRESENT"
    else:
        status = "AXIOMS_WITHIN_REVIEWED_ALLOWLIST"
    result = {
        "status": status,
        "observed_axioms": observed,
        "reviewed_allowlist": allowed,
        "unreviewed_axioms": unexpected,
        "audit_sha256": audit.get("audit_sha256"),
        "assurance_boundary": {
            "allowlist_is_not_a_proof_of_soundness": True,
            "axiom_policy_review_is_not_statement_fidelity": True,
            "automatic_claim_acceptance": False,
        },
    }
    result["policy_sha256"] = _digest(result)
    return result


def register_statement_traceability_review(
    registry: ProofRegistry,
    *,
    review_id: str,
    claim_id: str,
    formal_check_id: str,
    decision: str,
    statement_match: bool,
    reviewer: str,
    review_record_id: str,
    mapping_rationale: str,
    assumption_ids: Iterable[str] = (),
    expected_artifact_sha256: str,
) -> ProofRegistry:
    """Attach an explicit human traceability decision without changing claim state.

    APPROVED requires a passing formal check and reviewer-attested statement match.
    The function does not attempt to infer mathematical equivalence.
    """
    if not isinstance(registry, ProofRegistry):
        raise TypeError("registry must be a ProofRegistry")
    errors = registry.validate()
    if errors:
        raise ValueError("proof registry must validate: " + "; ".join(errors))
    required = {
        "review_id": review_id, "claim_id": claim_id,
        "formal_check_id": formal_check_id, "reviewer": reviewer,
        "review_record_id": review_record_id,
        "mapping_rationale": mapping_rationale,
        "expected_artifact_sha256": expected_artifact_sha256,
    }
    for field, value in required.items():
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{field} must be non-empty")
    if decision not in {"APPROVED", "REJECTED", "NEEDS_REVIEW"}:
        raise ValueError("decision must be APPROVED, REJECTED, or NEEDS_REVIEW")
    if not isinstance(statement_match, bool):
        raise ValueError("statement_match must be an explicit boolean attestation")
    if len(expected_artifact_sha256) != 64 or any(
        char not in "0123456789abcdef" for char in expected_artifact_sha256.lower()
    ):
        raise ValueError("expected_artifact_sha256 must be a SHA-256 hex digest")

    checks = [item for item in registry.formal_checks if item.id == formal_check_id]
    if len(checks) != 1:
        raise KeyError(f"unknown formal check: {formal_check_id}")
    check = checks[0]
    if check.claim_id != claim_id:
        raise ValueError("formal check is attached to a different claim")
    if check.artifact_sha256 != expected_artifact_sha256:
        raise ValueError("review artifact hash does not match registered formal check")
    if decision == "APPROVED":
        if check.formal_check_status != "FORMAL_CHECK_PASSED":
            raise ValueError("APPROVED requires FORMAL_CHECK_PASSED")
        if statement_match is not True:
            raise ValueError("APPROVED requires reviewer-attested statement_match=True")
    if decision == "REJECTED" and statement_match is True:
        raise ValueError("REJECTED cannot assert statement_match=True")

    assumptions = tuple(sorted(set(assumption_ids)))
    known_assumptions = {item.id for item in registry.assumptions}
    if not set(assumptions).issubset(known_assumptions):
        raise ValueError("review references unknown assumption ids")
    if any(item.id == review_id for item in registry.traceability_reviews):
        raise ValueError(f"duplicate traceability review id: {review_id}")

    review = TheoremClaimTraceability(
        id=review_id, claim_id=claim_id, formal_check_id=formal_check_id,
        decision=decision, statement_match=statement_match, reviewer=reviewer,
        review_record_id=review_record_id, mapping_rationale=mapping_rationale,
        assumption_ids=assumptions, artifact_sha256=expected_artifact_sha256,
    )
    updated = ProofRegistry(
        claims=list(registry.claims),
        assumptions=list(registry.assumptions),
        dependencies=list(registry.dependencies),
        formal_checks=list(registry.formal_checks),
        traceability_reviews=list(registry.traceability_reviews) + [review],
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
    final_errors = updated.validate()
    if final_errors:
        raise ValueError("traceability review failed registry validation: " + "; ".join(final_errors))
    return updated


def verify_traceability_record_integrity(
    registry: ProofRegistry,
    *,
    review_id: str,
) -> dict[str, Any]:
    """Check registry linkage, artifact hash binding, and review record presence."""
    matches = [item for item in registry.traceability_reviews if item.id == review_id]
    if len(matches) != 1:
        return {"valid": False, "errors": ["traceability review missing or duplicated"]}
    review = matches[0]
    checks = [item for item in registry.formal_checks if item.id == review.formal_check_id]
    errors = []
    if len(checks) != 1:
        errors.append("formal check missing or duplicated")
    elif checks[0].artifact_sha256 != review.artifact_sha256:
        errors.append("formal-check artifact hash mismatch")
    if review.decision == "APPROVED" and len(checks) == 1 and (
        not review.statement_match or checks[0].formal_check_status != "FORMAL_CHECK_PASSED"
    ):
        errors.append("approved review lacks passing check or statement-match attestation")
    errors.extend(registry.validate())
    return {
        "valid": not errors, "errors": sorted(set(errors)),
        "review_id": review_id, "formal_check_id": review.formal_check_id,
        "claim_id": review.claim_id, "decision": review.decision,
        "statement_match_attested": review.statement_match,
        "automatic_claim_acceptance": False,
    }


def register_axiom_audit(
    registry: ProofRegistry,
    *,
    audit_id: str,
    formal_check_id: str,
    audit: Mapping[str, Any],
    policy: Mapping[str, Any] | None = None,
) -> ProofRegistry:
    """Persist an axiom audit beside its exact registered Lean artifact."""
    if not isinstance(registry, ProofRegistry):
        raise TypeError("registry must be a ProofRegistry")
    errors = registry.validate()
    if errors:
        raise ValueError("proof registry must validate: " + "; ".join(errors))
    if not isinstance(audit_id, str) or not audit_id.strip():
        raise ValueError("audit_id must be non-empty")
    if any(item.id == audit_id for item in registry.axiom_audits):
        raise ValueError(f"duplicate axiom-audit id: {audit_id}")
    checks = [item for item in registry.formal_checks if item.id == formal_check_id]
    if len(checks) != 1:
        raise KeyError(f"unknown formal check: {formal_check_id}")
    check = checks[0]
    source_hash = audit.get("source_sha256")
    if source_hash != check.artifact_sha256:
        raise ValueError("axiom audit source hash does not match formal-check artifact")
    audit_hash = audit.get("audit_sha256")
    if not isinstance(audit_hash, str) or len(audit_hash) != 64:
        raise ValueError("audit must include an audit_sha256 digest")
    status = audit.get("status")
    allowed_statuses = {
        "AXIOM_AUDIT_COMPLETE", "AXIOM_AUDIT_FAILED",
        "AXIOM_AUDIT_NOT_RUN", "AXIOM_AUDIT_TIMEOUT",
        "AXIOM_AUDIT_EXECUTION_ERROR", "AXIOM_AUDIT_UNPARSED",
    }
    if status not in allowed_statuses:
        raise ValueError("invalid axiom-audit status")
    policy_status = "NOT_ASSESSED"
    if policy is not None:
        if policy.get("audit_sha256") != audit_hash:
            raise ValueError("axiom policy references a different audit digest")
        policy_status = str(policy.get("status", "NOT_ASSESSED"))
    item = AxiomAuditEvidence(
        id=audit_id, formal_check_id=formal_check_id, status=status,
        source_sha256=source_hash, audit_sha256=audit_hash,
        axioms=tuple(sorted(set(audit.get("axioms", [])))),
        policy_status=policy_status,
        record={"audit": dict(audit), "policy": dict(policy) if policy is not None else None},
    )
    updated = ProofRegistry(
        claims=list(registry.claims),
        assumptions=list(registry.assumptions),
        dependencies=list(registry.dependencies),
        formal_checks=list(registry.formal_checks),
        traceability_reviews=list(registry.traceability_reviews),
        axiom_audits=list(registry.axiom_audits) + [item],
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
    final_errors = updated.validate()
    if final_errors:
        raise ValueError("axiom audit failed registry validation: " + "; ".join(final_errors))
    return updated
