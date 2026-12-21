"""Deterministic structural audit of mathematical proof-obligation graphs.

This audits metadata and graph structure only. It does not prove propositions,
validate Lean semantics, or promote claims.
"""
from __future__ import annotations
from collections import deque
from typing import Any

SCHEMA = "imia.proof-dependency-audit.v1"
_ALLOWED_STATES = {"OPEN", "IN_REVIEW", "VERIFIED", "REJECTED", "INCONCLUSIVE"}

def audit_proof_dependencies(manifest: dict[str, Any]) -> dict[str, Any]:
    """Audit obligation IDs, references, cycles, reachability and assumptions.

    Edges point from an obligation to the obligations it requires.
    """
    if type(manifest) is not dict or manifest.get("schema") != "imia.proof-obligations.v1":
        raise ValueError("unsupported proof-obligations schema")
    target = manifest.get("target_claim_id")
    if not isinstance(target, str) or not target.strip():
        raise ValueError("target_claim_id is required")
    obligations = manifest.get("obligations")
    if not isinstance(obligations, list) or not obligations:
        raise ValueError("obligations must be a nonempty list")
    nodes: dict[str, dict[str, Any]] = {}
    errors: list[dict[str, str]] = []
    for i, item in enumerate(obligations):
        if type(item) is not dict:
            errors.append({"code": "INVALID_OBLIGATION", "item": str(i)})
            continue
        oid = item.get("id")
        if not isinstance(oid, str) or not oid.strip():
            errors.append({"code": "INVALID_ID", "item": str(i)})
            continue
        if oid in nodes:
            errors.append({"code": "DUPLICATE_ID", "obligation_id": oid})
            continue
        deps, assumptions = item.get("depends_on", []), item.get("assumptions", [])
        state, claim_id = item.get("status", "OPEN"), item.get("claim_id")
        if not isinstance(deps, list) or any(not isinstance(x, str) or not x.strip() for x in deps):
            errors.append({"code": "INVALID_DEPENDENCIES", "obligation_id": oid}); deps = []
        if len(deps) != len(set(deps)):
            errors.append({"code": "DUPLICATE_DEPENDENCY", "obligation_id": oid})
        if not isinstance(assumptions, list) or any(not isinstance(x, str) or not x.strip() for x in assumptions):
            errors.append({"code": "INVALID_ASSUMPTIONS", "obligation_id": oid}); assumptions = []
        if state not in _ALLOWED_STATES:
            errors.append({"code": "INVALID_STATUS", "obligation_id": oid}); state = "OPEN"
        if not isinstance(claim_id, str) or not claim_id.strip():
            errors.append({"code": "MISSING_CLAIM_MAPPING", "obligation_id": oid}); claim_id = ""
        nodes[oid] = {"depends_on": deps, "status": state, "claim_id": claim_id, "assumptions": assumptions}
    for oid, node in nodes.items():
        for dep in node["depends_on"]:
            if dep not in nodes:
                errors.append({"code": "MISSING_DEPENDENCY", "obligation_id": oid, "dependency_id": dep})
    # Iterative three-colour DFS avoids recursion limits.
    colour = {oid: 0 for oid in nodes}; cycles: list[list[str]] = []
    for start in sorted(nodes):
        if colour[start]: continue
        stack: list[tuple[str, int]] = [(start, 0)]; path: list[str] = []; positions: dict[str, int] = {}
        while stack:
            oid, idx = stack[-1]
            if colour[oid] == 0:
                colour[oid] = 1; positions[oid] = len(path); path.append(oid)
            deps = sorted(d for d in nodes[oid]["depends_on"] if d in nodes)
            if idx < len(deps):
                dep = deps[idx]; stack[-1] = (oid, idx + 1)
                if colour[dep] == 0: stack.append((dep, 0))
                elif colour[dep] == 1:
                    cycle = path[positions[dep]:] + [dep]
                    if cycle not in cycles: cycles.append(cycle)
            else:
                stack.pop(); colour[oid] = 2; positions.pop(oid, None)
                if path and path[-1] == oid: path.pop()
    cycles.sort(key=lambda c: tuple(c))
    roots = sorted(oid for oid, n in nodes.items() if n["claim_id"] == target)
    if not roots: errors.append({"code": "TARGET_CLAIM_UNMAPPED", "target_claim_id": target})
    reachable: set[str] = set(); queue = deque(roots)
    while queue:
        oid = queue.popleft()
        if oid in reachable: continue
        reachable.add(oid); queue.extend(sorted(d for d in nodes[oid]["depends_on"] if d in nodes))
    disconnected = sorted(set(nodes) - reachable)
    unresolved = sorted(oid for oid, n in nodes.items() if oid in reachable and n["status"] != "VERIFIED")
    assumptions = sorted({a for oid in reachable for a in nodes[oid]["assumptions"]})
    errors.extend({"code": "DEPENDENCY_CYCLE", "cycle": " -> ".join(c)} for c in cycles)
    return {
        "schema": SCHEMA, "target_claim_id": target, "obligation_count": len(nodes),
        "target_roots": roots, "reachable_obligations": sorted(reachable),
        "disconnected_obligations": disconnected, "unresolved_obligations": unresolved,
        "declared_assumptions": assumptions, "cycles": cycles, "errors": errors,
        "structurally_valid": not errors, "proof_complete": False, "claim_promoted": False,
        "proof_registry_mutated": False,
        "limitations": [
            "This is a metadata and graph-structure audit, not a mathematical proof.",
            "VERIFIED is caller-supplied and is not independently authenticated.",
            "Assumption strings are reported, not semantically checked against Lean declarations.",
            "Acyclic dependency metadata does not establish theorem validity.",
        ],
    }
