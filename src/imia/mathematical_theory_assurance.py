"""Formal assurance orchestration for synthesized mathematical theories.

This module composes the existing Lean kernel, axiom audit, and human
traceability-review interfaces. It never generates a proof or promotes a claim.
"""
from __future__ import annotations
from hashlib import sha256
import json
from pathlib import Path
from typing import Any, Mapping

from imia.formal_kernel import verify_lean_artifact
from imia.theorem_assurance import (
    audit_lean_axioms, classify_axiom_policy, register_axiom_audit,
    register_statement_traceability_review,
)
from imia.proof_registry import ProofRegistry

def _digest(value: Any) -> str:
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                             ensure_ascii=False, allow_nan=False).encode()).hexdigest()

def verify_theory_formalization(
    theory: Mapping[str, Any], *, candidate_id: str, proof_path: str | Path,
    theorem_name: str, claim_id: str, registry: ProofRegistry,
    formal_check_id: str, axiom_audit_id: str, lean: str = "lean",
    timeout: float = 30.0, dependency_paths=(), repository_commit: str | None = None,
    reviewed_axioms=(), reviewer: str | None = None,
    review_record_id: str | None = None, review_id: str | None = None,
    statement_match: bool | None = None, mapping_rationale: str | None = None,
    assumption_ids=(),
) -> dict[str, Any]:
    """Compile a supplied Lean artifact and bind it to one theory candidate.

    A reviewer may optionally submit an explicit statement-fidelity attestation.
    Without it, the formal check and axiom audit are retained while the mapping
    remains NEEDS_REVIEW. Compiler success alone never accepts the claim.
    """
    if not isinstance(registry, ProofRegistry):
        raise TypeError("registry must be a ProofRegistry")
    errors = registry.validate()
    if errors:
        raise ValueError("registry must validate: " + "; ".join(errors))
    if theory.get("schema") != "imia.candidate-theory-synthesis/1.0":
        raise ValueError("unsupported candidate-theory synthesis")
    payload = {k:v for k,v in theory.items() if k != "synthesis_sha256"}
    if theory.get("synthesis_sha256") != _digest(payload):
        raise ValueError("candidate-theory synthesis digest mismatch")
    if not candidate_id.strip() or not claim_id.strip():
        raise ValueError("candidate_id and claim_id must be non-empty")
    if claim_id not in {x.id for x in registry.claims}:
        raise KeyError("claim_id is not registered")
    matches = []
    for item in theory.get("theories", []):
        matches.extend(x for x in item.get("relations", []) if x.get("candidate_id") == candidate_id)
    if len(matches) != 1:
        raise ValueError("candidate_id must resolve to exactly one synthesized relation")
    relation = matches[0].get("relation")
    if not isinstance(relation, Mapping):
        raise ValueError("candidate relation is missing")
    source_binding = {
        "synthesis_sha256": theory["synthesis_sha256"],
        "candidate_id": candidate_id, "relation": dict(relation),
        "theorem_name": theorem_name, "claim_id": claim_id,
    }
    binding_sha = _digest(source_binding)
    formal = verify_lean_artifact(
        proof_path, theorem_name=theorem_name, claim_id=claim_id,
        registry=registry, evidence_id=formal_check_id,
        dependency_paths=dependency_paths, lean=lean, timeout=timeout,
        repository_commit=repository_commit,
    )
    updated = ProofRegistry.from_dict(formal["updated_registry"])
    audit = audit_lean_axioms(proof_path, theorem_name=theorem_name,
                              lean=lean, timeout=timeout)
    policy = classify_axiom_policy(audit, reviewed_allowlist=reviewed_axioms)
    audit_registered = False
    if isinstance(audit.get("audit_sha256"), str) and len(audit["audit_sha256"]) == 64:
        updated = register_axiom_audit(
            updated, audit_id=axiom_audit_id, formal_check_id=formal_check_id,
            audit=audit, policy=policy,
        )
        audit_registered = True
    review_status = "NEEDS_REVIEW"
    if any(x is not None for x in (reviewer, review_record_id, review_id,
                                   statement_match, mapping_rationale)):
        if not all(isinstance(x, str) and x.strip()
                   for x in (reviewer, review_record_id, review_id, mapping_rationale)):
            raise ValueError("complete reviewer identity, review IDs, and rationale are required")
        if not isinstance(statement_match, bool):
            raise ValueError("statement_match must be an explicit reviewer boolean")
        decision = "APPROVED" if statement_match and formal["execution"]["formal_check_status"] == "FORMAL_CHECK_PASSED" else "NEEDS_REVIEW"
        updated = register_statement_traceability_review(
            updated, review_id=review_id, claim_id=claim_id,
            formal_check_id=formal_check_id, decision=decision,
            statement_match=statement_match, reviewer=reviewer,
            review_record_id=review_record_id, mapping_rationale=mapping_rationale,
            assumption_ids=assumption_ids,
            expected_artifact_sha256=formal["source_sha256"],
        )
        review_status = decision
    result = {
        "schema": "imia.theory-formal-assurance/1.0",
        "candidate_id": candidate_id, "claim_id": claim_id,
        "source_binding": source_binding, "source_binding_sha256": binding_sha,
        "formal_check": formal, "axiom_audit": audit, "axiom_policy": policy,
        "axiom_audit_registered": audit_registered,
        "statement_traceability_status": review_status,
        "registry": updated.to_dict(),
        "governance": {
            "formal_check_is_claim_acceptance": False,
            "axiom_allowlist_is_soundness_proof": False,
            "candidate_relation_equivalence_automatically_proven": False,
            "independent_reproduction_completed": False,
            "automatic_claim_promotion": False,
            "human_review_required": True,
        },
        "limitations": [
            "The caller-supplied Lean theorem is compiled; no proof is generated from the candidate relation.",
            "The candidate-to-theorem mapping is bound by digest but requires human semantic review.",
            "Lean execution is not sandboxed and dependency fingerprints do not prove environment resolution.",
            "Axiom policy allowlists are reviewer controls, not proofs of soundness.",
            "This operation is not independent reproduction across distinct environments.",
        ],
    }
    result["assurance_sha256"] = _digest(result)
    return result
