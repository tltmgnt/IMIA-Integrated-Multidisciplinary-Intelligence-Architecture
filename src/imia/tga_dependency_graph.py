"""Fail-closed dependency-graph assurance for TGA-Ω transformation plans.

This module validates planning dependencies only. It never schedules or executes
plans, grants authorization, or treats graph validity as evidence of gap closure.
"""
from __future__ import annotations

import heapq
from collections.abc import Mapping, Sequence
from typing import Any

from imia.tga_transformation_plan import validate_transformation_plan


def assess_transformation_dependencies(plans: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """Assess a collection of plans and return deterministic graph diagnostics.

    Dependencies point from a plan to its prerequisites. A plan is BLOCKED when
    its contract is invalid, a prerequisite is missing, it participates in a
    cycle, or any prerequisite is blocked. A topological order is returned only
    when every supplied plan is structurally valid and the graph is complete
    and acyclic.
    """
    if isinstance(plans, (str, bytes)) or not isinstance(plans, Sequence):
        raise ValueError("plans must be a sequence of transformation-plan objects")

    by_id: dict[str, Mapping[str, Any]] = {}
    contract_errors: dict[str, list[str]] = {}
    input_errors: list[str] = []
    for index, plan in enumerate(plans):
        if not isinstance(plan, Mapping):
            input_errors.append(f"plans[{index}] must be an object")
            continue
        plan_id = plan.get("plan_id")
        if not isinstance(plan_id, str) or not plan_id.strip():
            input_errors.append(f"plans[{index}] has no valid plan_id")
            continue
        if plan_id in by_id:
            input_errors.append(f"duplicate plan_id: {plan_id}")
            continue
        by_id[plan_id] = plan
        errors = validate_transformation_plan(plan)
        if errors:
            contract_errors[plan_id] = errors

    dependencies: dict[str, list[str]] = {}
    missing: dict[str, list[str]] = {}
    for plan_id, plan in by_id.items():
        raw = plan.get("dependencies")
        deps = list(raw) if isinstance(raw, (list, tuple)) and all(
            isinstance(item, str) and item.strip() for item in raw
        ) else []
        dependencies[plan_id] = sorted(set(deps))
        absent = sorted(dep for dep in dependencies[plan_id] if dep not in by_id)
        if absent:
            missing[plan_id] = absent

    # Three-colour DFS identifies the actual cycle members, not merely nodes
    # downstream of a cycle.
    colour: dict[str, int] = {node: 0 for node in by_id}
    stack: list[str] = []
    cycle_nodes: set[str] = set()

    def visit(node: str) -> None:
        colour[node] = 1
        stack.append(node)
        for prerequisite in dependencies[node]:
            if prerequisite not in by_id:
                continue
            if colour[prerequisite] == 0:
                visit(prerequisite)
            elif colour[prerequisite] == 1:
                cycle_nodes.update(stack[stack.index(prerequisite):])
        stack.pop()
        colour[node] = 2

    for node in sorted(by_id):
        if colour[node] == 0:
            visit(node)

    reasons: dict[str, list[str]] = {node: [] for node in by_id}
    for node, errors in contract_errors.items():
        reasons[node].extend(f"INVALID_PLAN: {error}" for error in errors)
    for node, absent in missing.items():
        reasons[node].append("MISSING_DEPENDENCY: " + ", ".join(absent))
    for node in sorted(cycle_nodes):
        reasons[node].append("DEPENDENCY_CYCLE")

    # Propagate blocking transitively from invalid/missing/cyclic prerequisites.
    changed = True
    while changed:
        changed = False
        for node in sorted(by_id):
            for prerequisite in dependencies[node]:
                if prerequisite in by_id and reasons[prerequisite]:
                    reason = f"BLOCKED_DEPENDENCY: {prerequisite}"
                    if reason not in reasons[node]:
                        reasons[node].append(reason)
                        changed = True

    indegree = {node: 0 for node in by_id}
    dependents: dict[str, list[str]] = {node: [] for node in by_id}
    for node, prereqs in dependencies.items():
        for prerequisite in prereqs:
            if prerequisite in by_id:
                indegree[node] += 1
                dependents[prerequisite].append(node)
    ready = [node for node, degree in indegree.items() if degree == 0]
    heapq.heapify(ready)
    order: list[str] = []
    while ready:
        node = heapq.heappop(ready)
        order.append(node)
        for dependent in sorted(dependents[node]):
            indegree[dependent] -= 1
            if indegree[dependent] == 0:
                heapq.heappush(ready, dependent)

    graph_valid = (
        not input_errors and not contract_errors and not missing
        and not cycle_nodes and len(order) == len(by_id)
    )
    plan_results = [
        {
            "plan_id": node,
            "status": "READY" if not reasons[node] and graph_valid else "BLOCKED",
            "dependencies": dependencies[node],
            "reasons": sorted(reasons[node]) if reasons[node] else (
                [] if graph_valid else ["GRAPH_NOT_VALID"]
            ),
        }
        for node in sorted(by_id)
    ]
    return {
        "schema": "imia.tga.transformation-dependency-graph.v1",
        "status": "VALID" if graph_valid else "BLOCKED",
        "plan_count": len(by_id),
        "plan_results": plan_results,
        "input_errors": sorted(input_errors),
        "invalid_plan_ids": sorted(contract_errors),
        "missing_dependencies": missing,
        "cycle_plan_ids": sorted(cycle_nodes),
        "topological_order": order if graph_valid else [],
        "execution": "NOT_AUTHORIZED",
        "authorization": "NOT_REQUESTED",
        "gap_closure": "NOT_AUTHORIZED",
        "interpretation": (
            "READY indicates only that supplied plan contracts and their "
            "dependency graph are structurally complete and acyclic. It does "
            "not establish prerequisite completion, evidence truth, safety, "
            "authorization, execution, or research-gap resolution."
        ),
    }
