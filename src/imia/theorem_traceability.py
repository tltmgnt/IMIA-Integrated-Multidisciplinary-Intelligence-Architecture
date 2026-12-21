"""Human-reviewed mapping between Lean declarations and IMIA claims.

Text normalization is intentionally limited to whitespace folding. It is a
screening check, not semantic equivalence or proof of statement fidelity.
"""
from __future__ import annotations

import re

from imia.proof_registry import (
    Claim,
    ProofRegistry,
    TheoremClaimTraceability,
)


def _normalize_statement(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip()


def register_theorem_claim_mapping(
    registry: ProofRegistry,
    *,
    review_id: str,
    claim_id: str,
    formal_check_id: str,
    decision: str,
    reviewer: str,
    review_record_id: str,
    mapping_rationale: str,
    assumption_ids: tuple[str, ...] = (),
) -> ProofRegistry:
    """Record a human decision on theorem/claim correspondence.

    APPROVED is permitted only when whitespace-normalized statements match
    exactly and the referenced Lean check passed. The caller supplies the
    human reviewer and durable review-record identifier. No claim is promoted.
    """
    if not isinstance(registry, ProofRegistry):
        raise TypeError("registry must be a ProofRegistry")
    errors = registry.validate()
    if errors:
        raise ValueError("proof registry must validate: " + "; ".join(errors))
    for name, value in {
        "review_id": review_id,
        "reviewer": reviewer,
        "review_record_id": review_record_id,
        "mapping_rationale": mapping_rationale,
    }.items():
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{name} must be a non-empty string")
    if decision not in {"APPROVED", "REJECTED", "NEEDS_REVIEW"}:
        raise ValueError("decision must be APPROVED, REJECTED, or NEEDS_REVIEW")
    if any(item.id == review_id for item in registry.traceability_reviews):
        raise ValueError(f"duplicate traceability review id: {review_id}")

    claims = {item.id: item for item in registry.claims}
    claim = claims.get(claim_id)
    if claim is None:
        raise KeyError(f"unknown claim: {claim_id}")
    checks = {item.id: item for item in registry.formal_checks}
    check = checks.get(formal_check_id)
    if check is None:
        raise KeyError(f"unknown formal check: {formal_check_id}")
    if check.claim_id != claim_id:
        raise ValueError("formal check is not linked to the requested claim")

    record = check.record
    theorem_statement = record.get("theorem_statement")
    if not isinstance(theorem_statement, str) or not theorem_statement.strip():
        raise ValueError("formal-check record has no theorem_statement")
    claim_statement = claim.statement
    statement_match = _normalize_statement(theorem_statement) == _normalize_statement(claim_statement)
    assumptions = tuple(assumption_ids)
    known_assumptions = {item.id for item in registry.assumptions}
    if len(assumptions) != len(set(assumptions)):
        raise ValueError("assumption_ids must be unique")
    if not set(assumptions).issubset(known_assumptions):
        raise ValueError("assumption_ids contains an unknown assumption")
    if decision == "APPROVED":
        if not statement_match:
            raise ValueError("cannot approve a theorem/claim mapping with mismatched statements")
        if check.formal_check_status != "FORMAL_CHECK_PASSED":
            raise ValueError("cannot approve mapping without a passed formal check")

    review = TheoremClaimTraceability(
        id=review_id,
        claim_id=claim_id,
        formal_check_id=formal_check_id,
        decision=decision,
        statement_match=statement_match,
        reviewer=reviewer,
        review_record_id=review_record_id,
        mapping_rationale=mapping_rationale,
        assumption_ids=assumptions,
        artifact_sha256=check.artifact_sha256,
    )
    revised_claims = []
    for item in registry.claims:
        if item.id == claim_id:
            revised_claims.append(Claim(
                id=item.id,
                statement=item.statement,
                status=item.status,
                evidence_ids=tuple(dict.fromkeys(item.evidence_ids + (review_id,))),
                provenance=item.provenance + (f"traceability-review:{review_id}",),
            ))
        else:
            revised_claims.append(item)
    return ProofRegistry(
        claims=revised_claims,
        assumptions=list(registry.assumptions),
        dependencies=list(registry.dependencies),
        formal_checks=list(registry.formal_checks),
        traceability_reviews=registry.traceability_reviews + [review],
    )
