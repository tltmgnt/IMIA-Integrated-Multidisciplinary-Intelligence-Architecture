"""Milestone 33: deterministic proof dependency and assumption impact analysis.

The engine computes a revalidation plan from declared registry relationships. It
never mutates claim states or assumes that an undeclared semantic dependency is
absent. Graph reachability is only as complete as the registered dependency data.
"""
from __future__ import annotations

from collections import defaultdict, deque
from hashlib import sha256
import json
from typing import Any, Iterable, Mapping

from imia.proof_registry import ProofRegistry


CHANGE_TYPES = frozenset({
    "claim", "assumption", "axiom", "formal_check", "artifact", "dependency"
})
CHANGE_KINDS = frozenset({
    "ADDED", "MODIFIED", "REMOVED", "REJECTED", "RETIRED", "REVOKED"
})


def _digest(value: Any) -> str:
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                             ensure_ascii=False, allow_nan=False).encode("utf-8")).hexdigest()


def _unique(values: Iterable[str]) -> list[str]:
    return sorted(set(values))


def _topological_order(nodes: set[str], edges: set[tuple[str, str]]) -> tuple[list[str], list[str]]:
    """Return prerequisite-first order and deterministic nodes participating in cycles."""
    outgoing: dict[str, set[str]] = defaultdict(set)
    indegree = {node: 0 for node in nodes}
    for prerequisite, dependent in edges:
        if prerequisite in nodes and dependent in nodes and dependent not in outgoing[prerequisite]:
            outgoing[prerequisite].add(dependent)
            indegree[dependent] += 1
    ready = deque(sorted(node for node, degree in indegree.items() if degree == 0))
    ordered = []
    while ready:
        node = ready.popleft()
        ordered.append(node)
        for dependent in sorted(outgoing[node]):
            indegree[dependent] -= 1
            if indegree[dependent] == 0:
                ready.append(dependent)
    remaining = nodes - set(ordered)
    cyclic_set: set[str] = set()
    for start in sorted(remaining):
        stack = list(outgoing.get(start, ()))
        seen: set[str] = set()
        while stack:
            node = stack.pop()
            if node == start:
                cyclic_set.add(start)
                break
            if node in seen or node not in remaining:
                continue
            seen.add(node)
            stack.extend(outgoing.get(node, ()))
    cyclic = sorted(cyclic_set)
    return ordered + sorted(remaining), cyclic


def analyze_proof_dependency_impact(
    registry: ProofRegistry,
    *,
    changes: Iterable[Mapping[str, Any]],
) -> dict[str, Any]:
    """Compute impacted proofs, evidence, cycles, and revalidation order.

    Each change requires change_id, entity_type, entity_id, change_kind and
    new_digest. old_digest is optional only for ADDED changes. The input is
    declarative; the registry is not modified.
    """
    if not isinstance(registry, ProofRegistry):
        raise TypeError("registry must be a ProofRegistry")
    registry_errors = registry.validate()
    if registry_errors:
        raise ValueError("registry must validate: " + "; ".join(registry_errors))

    normalized = []
    seen_change_ids = set()
    for raw in changes:
        if not isinstance(raw, Mapping):
            raise TypeError("each change must be a mapping")
        required = ("change_id", "entity_type", "entity_id", "change_kind", "new_digest")
        if any(not isinstance(raw.get(key), str) or not raw[key].strip() for key in required):
            raise ValueError("each change requires non-empty change_id, entity_type, entity_id, change_kind and new_digest")
        item = {key: raw[key].strip() for key in required}
        if item["change_id"] in seen_change_ids:
            raise ValueError(f"duplicate change_id: {item['change_id']}")
        seen_change_ids.add(item["change_id"])
        if item["entity_type"] not in CHANGE_TYPES:
            raise ValueError(f"unsupported entity_type: {item['entity_type']}")
        if item["change_kind"] not in CHANGE_KINDS:
            raise ValueError(f"unsupported change_kind: {item['change_kind']}")
        if len(item["new_digest"]) != 64 or any(c not in "0123456789abcdef" for c in item["new_digest"].lower()):
            raise ValueError("new_digest must be a SHA-256 hex digest")
        old_digest = raw.get("old_digest")
        if item["change_kind"] == "ADDED":
            if old_digest not in (None, ""):
                raise ValueError("ADDED changes must not declare old_digest")
        elif not isinstance(old_digest, str) or len(old_digest) != 64 or any(c not in "0123456789abcdef" for c in old_digest.lower()):
            raise ValueError("non-ADDED changes require a SHA-256 old_digest")
        item["old_digest"] = old_digest or None
        item["reason"] = str(raw.get("reason", "")).strip()
        normalized.append(item)
    normalized.sort(key=lambda item: item["change_id"])
    if not normalized:
        raise ValueError("at least one change is required")

    # The registry graph is prerequisite -> dependent.
    edges = {(d.prerequisite_id, d.dependent_id) for d in registry.dependencies}
    adjacency: dict[str, set[str]] = defaultdict(set)
    for left, right in edges:
        adjacency[left].add(right)

    impacted_claims: set[str] = set()
    impacted_checks: set[str] = set()
    impacted_audits: set[str] = set()
    impacted_reproductions: set[str] = set()
    impacted_nodes: set[str] = set()
    reasons: dict[str, set[str]] = defaultdict(set)
    direct_change_ids: set[str] = set()

    claims = {item.id: item for item in registry.claims}
    assumptions = {item.id: item for item in registry.assumptions}
    checks = {item.id: item for item in registry.formal_checks}
    audits = {item.id: item for item in registry.axiom_audits}
    reviews_by_assumption: dict[str, set[str]] = defaultdict(set)
    for review in registry.traceability_reviews:
        for assumption_id in review.assumption_ids:
            reviews_by_assumption[assumption_id].add(review.claim_id)

    for change in normalized:
        kind, entity_id = change["entity_type"], change["entity_id"]
        direct_change_ids.add(entity_id)
        impacted_nodes.add(entity_id)
        reasons[entity_id].add(f"{change['change_kind']}:{kind}:{change['change_id']}")

        if kind == "claim" and entity_id in claims:
            impacted_claims.add(entity_id)
        elif kind == "assumption":
            if entity_id in assumptions:
                impacted_claims.update(reviews_by_assumption.get(entity_id, set()))
        elif kind == "axiom":
            for audit in registry.axiom_audits:
                if entity_id in audit.axioms:
                    impacted_audits.add(audit.id)
                    impacted_checks.add(audit.formal_check_id)
        elif kind == "formal_check":
            if entity_id in checks:
                impacted_checks.add(entity_id)
        elif kind == "artifact":
            for check in registry.formal_checks:
                if check.artifact_sha256 == entity_id or check.id == entity_id:
                    impacted_checks.add(check.id)
        elif kind == "dependency":
            # Dependency IDs can be either endpoint IDs or a registered edge token.
            for prerequisite, dependent in edges:
                edge_id = f"{prerequisite}->{dependent}"
                if entity_id in {prerequisite, dependent, edge_id}:
                    impacted_nodes.update((prerequisite, dependent))

    # Propagate registered graph reachability from changed entities.
    queue = deque(sorted(impacted_nodes))
    visited = set(impacted_nodes)
    while queue:
        node = queue.popleft()
        for dependent in sorted(adjacency.get(node, ())):
            if dependent not in visited:
                visited.add(dependent)
                queue.append(dependent)
                reasons[dependent].add(f"downstream_of:{node}")

    impacted_nodes = visited
    for node in visited:
        if node in claims:
            impacted_claims.add(node)
        if node in checks:
            impacted_checks.add(node)
        for check in registry.formal_checks:
            if check.claim_id == node:
                impacted_checks.add(check.id)
                impacted_claims.add(check.claim_id)
        for assumption_id, claim_ids in reviews_by_assumption.items():
            if node == assumption_id:
                impacted_claims.update(claim_ids)

    for claim_id in impacted_claims:
        for check in registry.formal_checks:
            if check.claim_id == claim_id:
                impacted_checks.add(check.id)
    for audit in registry.axiom_audits:
        if audit.formal_check_id in impacted_checks or audit.id in impacted_nodes:
            impacted_audits.add(audit.id)
    for check in registry.formal_checks:
        if check.id in impacted_checks:
            impacted_claims.add(check.claim_id)
    for reproduction in registry.independent_reproductions:
        record = reproduction.record
        if (reproduction.source_sha256 in {
            check.artifact_sha256 for check in registry.formal_checks
            if check.id in impacted_checks
        } or record.get("formal_check_id") in impacted_checks
             or record.get("claim_id") in impacted_claims):
            impacted_reproductions.add(reproduction.id)

    # Add evidence nodes and claim -> formal-check -> audit/reproduction ordering.
    plan_nodes = set(impacted_claims) | set(impacted_checks) | set(impacted_audits) | set(impacted_reproductions)
    plan_edges: set[tuple[str, str]] = {
        (left, right) for left, right in edges
        if left in plan_nodes and right in plan_nodes
    }
    for check in registry.formal_checks:
        if check.id in impacted_checks and check.claim_id in plan_nodes:
            plan_edges.add((check.claim_id, check.id))
    for audit in registry.axiom_audits:
        if audit.id in impacted_audits and audit.formal_check_id in plan_nodes:
            plan_edges.add((audit.formal_check_id, audit.id))
    for reproduction in registry.independent_reproductions:
        if reproduction.id in impacted_reproductions:
            related = reproduction.record.get("formal_check_id")
            if related in plan_nodes:
                plan_edges.add((related, reproduction.id))
    order, cycles = _topological_order(plan_nodes, plan_edges)

    revalidation = []
    for node in order:
        if node in impacted_claims:
            revalidation.append({"target_type": "claim", "target_id": node, "action": "REVIEW_CLAIM_AND_TRACEABILITY"})
        elif node in impacted_checks:
            revalidation.append({"target_type": "formal_check", "target_id": node, "action": "RECOMPILE_EXACT_ARTIFACT"})
        elif node in impacted_audits:
            revalidation.append({"target_type": "axiom_audit", "target_id": node, "action": "RERUN_TRANSITIVE_AXIOM_AUDIT"})
        elif node in impacted_reproductions:
            revalidation.append({"target_type": "independent_reproduction", "target_id": node, "action": "REPEAT_CROSS_ENVIRONMENT_REPRODUCTION"})

    result = {
        "schema": "imia.proof-dependency-impact/1.0",
        "status": "IMPACT_ANALYSIS_COMPLETE" if not cycles else "IMPACT_ANALYSIS_HAS_CYCLES",
        "changes": normalized,
        "directly_changed_entities": sorted(direct_change_ids),
        "impacted_registry_nodes": sorted(impacted_nodes),
        "impacted_claim_ids": sorted(impacted_claims),
        "impacted_formal_check_ids": sorted(impacted_checks),
        "impacted_axiom_audit_ids": sorted(impacted_audits),
        "impacted_reproduction_ids": sorted(impacted_reproductions),
        "revalidation_plan": revalidation,
        "dependency_cycles": cycles,
        "impact_reasons": {key: sorted(value) for key, value in sorted(reasons.items())},
        "governance": {
            "registry_mutated": False,
            "claims_automatically_reopened": False,
            "evidence_automatically_invalidated": False,
            "undeclared_semantic_dependencies_detected": False,
            "impact_analysis_is_proof_of_invalidity": False,
            "human_review_required_for_state_transitions": True,
        },
    }
    result["analysis_sha256"] = _digest(result)
    return result
