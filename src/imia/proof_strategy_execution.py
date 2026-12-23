"""M44: bounded execution of reviewed proof searches in dependency order.

Execution uses M42's reviewed Lean runner. Composition is supplied as a
separately reviewed root search; this module does not invent Lean terms.
"""
from hashlib import sha256
import json
from typing import Any, Mapping

from imia.proof_strategy_evolution import plan_recursive_proof_strategy
from imia.proof_search import run_bounded_proof_search

SCHEMA = "imia.proof-strategy-execution/1.0"


def _hash(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                             ensure_ascii=False, allow_nan=False).encode()).hexdigest()


def _matches(goal, job):
    return (isinstance(job, Mapping)
            and job.get("lean_proposition") == goal["proposition"]
            and isinstance(job.get("candidate"), Mapping)
            and job["candidate"].get("candidate_id") == goal["goal_id"])


def execute_proof_strategy(*, root_goal_id, goals, jobs, project_dir,
                           max_depth=8, max_nodes=128, max_total_attempts=20,
                           timeout_seconds=120):
    """Run bounded M42 searches for reachable goals, prerequisites first.

    Each job supplies the M42 arguments except project_dir and limits. Root
    search must be a separately reviewed composition. The caller must ensure
    its Lean source actually uses the intended lemmas. No implicit proof
    substitution or semantic equivalence is asserted.
    """
    if type(max_total_attempts) is not int or not 1 <= max_total_attempts <= 100:
        raise ValueError("max_total_attempts must be between 1 and 100")
    if type(timeout_seconds) is not int or not 1 <= timeout_seconds <= 600:
        raise ValueError("timeout_seconds must be between 1 and 600")
    if not isinstance(jobs, Mapping):
        raise ValueError("jobs must be a mapping")
    plan = plan_recursive_proof_strategy(root_goal_id=root_goal_id, goals=goals,
                                         max_depth=max_depth, max_nodes=max_nodes)
    results = []
    accepted = {}
    used = 0
    if plan["status"] != "CYCLE_DETECTED":
        by_id = {g["goal_id"]: g for g in goals}
        reachable = set()
        pending = [root_goal_id]
        while pending:
            key = pending.pop()
            if key not in reachable:
                reachable.add(key)
                pending.extend(by_id[key].get("depends_on", []))
        for node in plan["strategy_nodes"]:
            key = node["goal_id"]
            if key not in reachable:
                continue
            deps = node["depends_on"]
            row = {"goal_id": key, "proposition_sha256": node["proposition_sha256"],
                   "depends_on": deps, "status": None}
            if node["depth"] > max_depth:
                row["status"] = "DEPTH_LIMIT"
            elif any(dep not in accepted for dep in deps):
                row["status"] = "BLOCKED_BY_DEPENDENCY"
            elif not _matches(by_id[key], jobs.get(key)):
                row["status"] = "MISSING_OR_MISMATCHED_JOB"
            elif used >= max_total_attempts:
                row["status"] = "ATTEMPT_BUDGET_EXHAUSTED"
            else:
                job = jobs[key]
                remaining = max_total_attempts - used
                limit = min(7, remaining)
                try:
                    result = run_bounded_proof_search(
                        candidate=job["candidate"], theorem_name=job["theorem_name"],
                        lean_proposition=job["lean_proposition"], project_dir=project_dir,
                        reviewed_specifications=job["reviewed_specifications"],
                        imports=job.get("imports", ("Mathlib",)),
                        allowed_tactics=job.get("allowed_tactics"),
                        max_attempts=limit, timeout_seconds=timeout_seconds)
                    used += result["attempt_count"]
                    row["search"] = result
                    row["status"] = result["search_outcome"]
                    if (result["search_outcome"] == "CANDIDATE_ACCEPTED_BY_LEAN"
                        and result["proposition_sha256"] == node["proposition_sha256"]):
                        accepted[key] = result["search_evidence_sha256"]
                except (KeyError, ValueError, OSError) as exc:
                    used += limit  # conservative: partial execution may have occurred
                    row["status"] = "EXECUTION_ERROR"
                    row["error"] = str(exc)
            results.append(row)
    root_ok = root_goal_id in accepted
    payload = {"schema": SCHEMA, "root_goal_id": root_goal_id,
               "plan_sha256": plan["strategy_sha256"], "plan_status": plan["status"],
               "max_total_attempts": max_total_attempts, "attempts_budget_used": used,
               "results": results, "accepted_evidence": accepted,
               "root_search_accepted": root_ok,
               "status": "ROOT_CANDIDATE_ACCEPTED_BY_LEAN" if root_ok else "ROOT_UNRESOLVED",
               "governance": {"composition_semantics_verified": False,
                              "independent_reproduction_completed": False,
                              "claim_promoted": False, "millennium_problem_solved": False,
                              "lean_execution_sandboxed": False, "human_review_required": True}}
    payload["execution_sha256"] = _hash(payload)
    return payload
