"""Audit declared theorem prerequisites against the IMIA proof registry.

This module reports missing/inactive assumptions and absent dependency edges.
It does not infer mathematical necessity or mutate claim governance states.
"""
from __future__ import annotations

from imia.proof_registry import ProofRegistry


def _find_cycles(registry: ProofRegistry) -> list[list[str]]:
    adjacency: dict[str, set[str]] = {}
    for edge in registry.dependencies:
        adjacency.setdefault(edge.prerequisite_id, set()).add(edge.dependent_id)
    visited: set[str] = set()
    active: list[str] = []
    active_set: set[str] = set()
    found: set[tuple[str, ...]] = set()

    def visit(node: str) -> None:
        if node in active_set:
            start = active.index(node)
            cycle = active[start:]
            rotations = [tuple(cycle[i:] + cycle[:i]) for i in range(len(cycle))]
            found.add(min(rotations))
            return
        if node in visited:
            return
        visited.add(node)
        active.append(node)
        active_set.add(node)
        for child in sorted(adjacency.get(node, ())):
            visit(child)
        active.pop()
        active_set.remove(node)

    nodes = {item.id for item in registry.claims} | {item.id for item in registry.assumptions}
    for node in sorted(nodes):
        visit(node)
    return [list(cycle) for cycle in sorted(found)]


def audit_theorem_prerequisites(
    registry: ProofRegistry,
    *,
    claim_id: str,
    formal_check_id: str,
    required_assumption_ids: tuple[str, ...] = (),
    required_claim_ids: tuple[str, ...] = (),
) -> dict[str, object]:
    """Return a deterministic, non-mutating prerequisite audit.

    Required IDs are supplied by the researcher/reviewer; the function checks
    registration, lifecycle state, and graph edges. It does not decide whether
    those prerequisites are mathematically sufficient or necessary.
    """
    if not isinstance(registry, ProofRegistry):
        raise TypeError("registry must be a ProofRegistry")
    errors = registry.validate()
    if errors:
        raise ValueError("proof registry must validate: " + "; ".join(errors))
    claims = {item.id: item for item in registry.claims}
    assumptions = {item.id: item for item in registry.assumptions}
    checks = {item.id: item for item in registry.formal_checks}
    if claim_id not in claims:
        raise KeyError(f"unknown claim: {claim_id}")
    check = checks.get(formal_check_id)
    if check is None:
        raise KeyError(f"unknown formal check: {formal_check_id}")
    if check.claim_id != claim_id:
        raise ValueError("formal check is not linked to the requested claim")
    if len(required_assumption_ids) != len(set(required_assumption_ids)):
        raise ValueError("required_assumption_ids must be unique")
    if len(required_claim_ids) != len(set(required_claim_ids)):
        raise ValueError("required_claim_ids must be unique")

    edge_pairs = {(edge.prerequisite_id, edge.dependent_id) for edge in registry.dependencies}
    missing_assumptions = sorted(item for item in required_assumption_ids if item not in assumptions)
    inactive_assumptions = sorted(
        item for item in required_assumption_ids
        if item in assumptions and assumptions[item].status != "ACTIVE"
    )
    missing_assumption_edges = sorted(
        [item, claim_id] for item in required_assumption_ids
        if item in assumptions and (item, claim_id) not in edge_pairs
    )
    missing_claims = sorted(item for item in required_claim_ids if item not in claims)
    missing_claim_edges = sorted(
        [item, claim_id] for item in required_claim_ids
        if item in claims and (item, claim_id) not in edge_pairs
    )
    non_supported_claims = sorted(
        item for item in required_claim_ids
        if item in claims and claims[item].status not in {"SUPPORTED", "REPRODUCED"}
    )
    cycles = _find_cycles(registry)
    failed_formal_check = check.formal_check_status != "FORMAL_CHECK_PASSED"
    traceability = [
        item for item in registry.traceability_reviews
        if item.claim_id == claim_id and item.formal_check_id == formal_check_id
    ]
    approved_mapping = any(item.decision == "APPROVED" for item in traceability)
    findings = []
    if missing_assumptions:
        findings.append("MISSING_ASSUMPTION_REGISTRATION")
    if inactive_assumptions:
        findings.append("INACTIVE_ASSUMPTION")
    if missing_assumption_edges:
        findings.append("MISSING_ASSUMPTION_DEPENDENCY_EDGE")
    if missing_claims:
        findings.append("MISSING_CLAIM_PREREQUISITE")
    if missing_claim_edges:
        findings.append("MISSING_CLAIM_DEPENDENCY_EDGE")
    if non_supported_claims:
        findings.append("UNSUPPORTED_CLAIM_PREREQUISITE")
    if cycles:
        findings.append("DEPENDENCY_CYCLE")
    if failed_formal_check:
        findings.append("FORMAL_CHECK_NOT_PASSED")
    if not approved_mapping:
        findings.append("TRACEABILITY_NOT_APPROVED")

    return {
        "claim_id": claim_id,
        "formal_check_id": formal_check_id,
        "formal_check_status": check.formal_check_status,
        "approved_traceability_present": approved_mapping,
        "required_assumption_ids": sorted(required_assumption_ids),
        "missing_assumption_ids": missing_assumptions,
        "inactive_assumption_ids": inactive_assumptions,
        "missing_assumption_edges": missing_assumption_edges,
        "required_claim_ids": sorted(required_claim_ids),
        "missing_claim_ids": missing_claims,
        "missing_claim_edges": missing_claim_edges,
        "non_supported_claim_ids": non_supported_claims,
        "dependency_cycles": cycles,
        "findings": sorted(findings),
        "prerequisites_clear": not findings,
        "mutated": False,
    }
