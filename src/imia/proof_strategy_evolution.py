"""Milestone 43: bounded recursive proof-strategy decomposition."""
from __future__ import annotations
from hashlib import sha256
import json
from typing import Any, Mapping, Sequence

SCHEMA = "imia.recursive-proof-strategy/1.0"

def _canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")

def _digest(value: Any) -> str:
    return sha256(_canonical(value)).hexdigest()

def _text(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a nonempty string")
    return value

def _valid_sha(value: Any) -> bool:
    if not isinstance(value, str) or len(value) != 64:
        return False
    try:
        int(value, 16)
        return True
    except ValueError:
        return False

def _cycle_path(nodes: Mapping[str, Mapping[str, Any]]) -> list[str] | None:
    visiting: list[str] = []
    visited: set[str] = set()
    def visit(key: str) -> list[str] | None:
        if key in visiting:
            return visiting[visiting.index(key):] + [key]
        if key in visited:
            return None
        visiting.append(key)
        for dep in sorted(nodes[key]["depends_on"]):
            found = visit(dep)
            if found:
                return found
        visiting.pop()
        visited.add(key)
        return None
    for key in sorted(nodes):
        found = visit(key)
        if found:
            return found
    return None

def _topological_order(nodes: Mapping[str, Mapping[str, Any]]) -> list[str]:
    order: list[str] = []
    seen: set[str] = set()
    def visit(key: str) -> None:
        if key in seen:
            return
        for dep in sorted(nodes[key]["depends_on"]):
            visit(dep)
        seen.add(key)
        order.append(key)
    for key in sorted(nodes):
        visit(key)
    return order

def _evidence_matches(goal: Mapping[str, Any], evidence: Any) -> bool:
    if not isinstance(evidence, Mapping):
        return False
    return (
        evidence.get("status") == "LEAN_ACCEPTED"
        and evidence.get("goal_id") == goal["goal_id"]
        and evidence.get("proposition_sha256") == sha256(goal["proposition"].encode("utf-8")).hexdigest()
        and _valid_sha(evidence.get("source_sha256"))
        and _valid_sha(evidence.get("artifact_sha256"))
        and isinstance(evidence.get("artifact_path"), str) and bool(evidence["artifact_path"].strip())
        and isinstance(evidence.get("evidence_id"), str) and bool(evidence["evidence_id"].strip())
    )

def plan_recursive_proof_strategy(
    *, root_goal_id: str, goals: Sequence[Mapping[str, Any]],
    accepted_subgoal_evidence: Mapping[str, Mapping[str, Any]] | None = None,
    root_composition_evidence: Mapping[str, Any] | None = None,
    max_depth: int = 8, max_nodes: int = 128,
) -> dict[str, Any]:
    """Plan caller-supplied recursive goal decomposition; do not infer proof."""
    _text(root_goal_id, "root_goal_id")
    if type(max_depth) is not int or not 0 <= max_depth <= 64:
        raise ValueError("max_depth must be an integer between 0 and 64")
    if type(max_nodes) is not int or not 1 <= max_nodes <= 4096:
        raise ValueError("max_nodes must be an integer between 1 and 4096")
    if not isinstance(goals, Sequence) or isinstance(goals, (str, bytes)) or not goals:
        raise ValueError("goals must be a nonempty sequence")
    if len(goals) > max_nodes:
        raise ValueError("goal count exceeds max_nodes")
    evidence_map = accepted_subgoal_evidence or {}
    if not isinstance(evidence_map, Mapping):
        raise ValueError("accepted_subgoal_evidence must be a mapping")
    by_id: dict[str, dict[str, Any]] = {}
    for raw in goals:
        if not isinstance(raw, Mapping):
            raise ValueError("each goal must be a mapping")
        key = _text(raw.get("goal_id"), "goal.goal_id")
        proposition = _text(raw.get("proposition"), f"{key}.proposition")
        deps, strategies = raw.get("depends_on", []), raw.get("strategies", [])
        if not isinstance(deps, list) or any(not isinstance(x, str) or not x for x in deps):
            raise ValueError(f"{key}.depends_on must be a list of goal IDs")
        if len(deps) != len(set(deps)) or key in deps:
            raise ValueError(f"{key}.depends_on must be unique and cannot include itself")
        if not isinstance(strategies, list) or any(not isinstance(x, str) or not x.strip() for x in strategies):
            raise ValueError(f"{key}.strategies must be a list of nonempty labels")
        if len(strategies) != len(set(strategies)):
            raise ValueError(f"{key}.strategies must be unique")
        if key in by_id:
            raise ValueError(f"duplicate goal_id: {key}")
        by_id[key] = {"goal_id": key, "proposition": proposition, "depends_on": deps, "strategies": strategies}
    if root_goal_id not in by_id:
        raise ValueError("root_goal_id is not present in goals")
    for key, goal in by_id.items():
        missing = sorted(set(goal["depends_on"]) - set(by_id))
        if missing:
            raise ValueError(f"{key} has unknown dependencies: {missing}")
    cycle = _cycle_path(by_id)
    if cycle:
        payload = {"schema": SCHEMA, "root_goal_id": root_goal_id, "status": "CYCLE_DETECTED",
                   "cycle_path": cycle, "goal_count": len(by_id), "strategy_nodes": [],
                   "root_goal_accepted": False,
                   "governance": {"caller_supplied_decomposition": True, "proof_execution_performed": False,
                                  "claim_promoted": False}}
        payload["strategy_sha256"] = _digest(payload)
        return payload
    order = _topological_order(by_id)
    depths: dict[str, int] = {}
    for key in order:
        depths[key] = 0 if not by_id[key]["depends_on"] else 1 + max(depths[d] for d in by_id[key]["depends_on"])
    rows: dict[str, dict[str, Any]] = {}
    for key in order:
        goal = by_id[key]
        prop_digest = sha256(goal["proposition"].encode("utf-8")).hexdigest()
        if depths[key] > max_depth:
            status, reason = "DEPTH_LIMIT", "maximum recursive decomposition depth exceeded"
        elif _evidence_matches(goal, evidence_map.get(key)):
            status, reason = "REUSED_VERIFIED_SUBGOAL", "exact proposition and Lean-accepted artifact evidence matched"
        elif any(rows[d]["status"] not in {"REUSED_VERIFIED_SUBGOAL", "SUBGOAL_ACCEPTED"} for d in goal["depends_on"]):
            status, reason = "BLOCKED_BY_DEPENDENCY", "one or more prerequisite goals are unresolved"
        elif not goal["strategies"]:
            status, reason = "DEAD_END", "no caller-supplied proof strategy is available"
        else:
            status, reason = "READY_FOR_SEARCH", "prerequisites are satisfied; bounded strategy attempts may be reviewed"
        rows[key] = {"goal_id": key, "proposition_sha256": prop_digest,
                     "depends_on": sorted(goal["depends_on"]), "depth": depths[key],
                     "strategies": list(goal["strategies"]), "status": status, "reason": reason,
                     "reused_evidence_id": evidence_map[key].get("evidence_id") if status == "REUSED_VERIFIED_SUBGOAL" else None,
                     "lineage": [*sorted(goal["depends_on"]), key]}
    root = by_id[root_goal_id]
    root_digest = sha256(root["proposition"].encode("utf-8")).hexdigest()
    comp = root_composition_evidence
    comp_ok = (
        isinstance(comp, Mapping) and comp.get("status") == "LEAN_ACCEPTED"
        and comp.get("goal_id") == root_goal_id and comp.get("proposition_sha256") == root_digest
        and _valid_sha(comp.get("source_sha256")) and _valid_sha(comp.get("artifact_sha256"))
        and isinstance(comp.get("artifact_path"), str) and bool(comp["artifact_path"].strip())
        and isinstance(comp.get("evidence_id"), str) and bool(comp.get("evidence_id").strip())
        and all(rows[d]["status"] in {"REUSED_VERIFIED_SUBGOAL", "SUBGOAL_ACCEPTED"} for d in root["depends_on"])
    )
    root_status = "ROOT_GOAL_ACCEPTED" if comp_ok else "ROOT_GOAL_UNRESOLVED"
    payload = {
        "schema": SCHEMA, "root_goal_id": root_goal_id, "status": root_status,
        "root_goal_accepted": comp_ok, "root_composition_evidence_id": comp.get("evidence_id") if comp_ok else None,
        "dependency_order": order, "goal_count": len(by_id), "max_depth": max_depth, "max_nodes": max_nodes,
        "strategy_nodes": [rows[k] for k in order],
        "ready_goal_ids": [k for k in order if rows[k]["status"] == "READY_FOR_SEARCH"],
        "blocked_goal_ids": [k for k in order if rows[k]["status"] == "BLOCKED_BY_DEPENDENCY"],
        "dead_end_goal_ids": [k for k in order if rows[k]["status"] in {"DEAD_END", "DEPTH_LIMIT"}],
        "governance": {"decomposition_source": "CALLER_SUPPLIED", "proof_strategies_executed": False,
                       "subgoal_evidence_reused_only_on_exact_digest_match": True,
                       "subgoal_acceptance_implies_root_proof": False,
                       "root_requires_verified_composition_artifact": True,
                       "independent_reproduction_completed": False, "claim_promoted": False,
                       "millennium_problem_solved": False, "human_review_required": True},
    }
    payload["strategy_sha256"] = _digest(payload)
    return payload
