"""Milestone 40: evidence-bound candidate lemma planning and bounded screening.

This module organizes proposed lemmas and proof strategies, checks dependency
metadata, and searches only caller-supplied finite assignments for counterexamples.
It does not discover mathematical truth, prove universal statements, or run Lean.
"""
from __future__ import annotations

from hashlib import sha256
import json
import math
from typing import Any, Mapping, Sequence

SCHEMA = "imia.lemma-discovery-campaign/1.0"
_ALLOWED_SENSES = {"==", "!=", "<=", ">=", "<", ">"}


def _digest(value: Any) -> str:
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"),
                     ensure_ascii=False, allow_nan=False).encode("utf-8")
    return sha256(raw).hexdigest()


def _validate_relation(relation: Mapping[str, Any]) -> None:
    if not isinstance(relation, Mapping):
        raise ValueError("relation must be a mapping")
    coefficients = relation.get("coefficients")
    if not isinstance(coefficients, Mapping) or not coefficients:
        raise ValueError("relation requires nonempty integer coefficients")
    if any(not isinstance(k, str) or not k for k in coefficients):
        raise ValueError("coefficient variable names must be nonempty strings")
    if any(type(v) is not int for v in coefficients.values()):
        raise ValueError("relation coefficients must be integers")
    if type(relation.get("rhs")) is not int or relation.get("sense") not in _ALLOWED_SENSES:
        raise ValueError("relation requires integer rhs and supported sense")


def _holds(relation: Mapping[str, Any], assignment: Mapping[str, int]) -> bool:
    _validate_relation(relation)
    coeffs = relation["coefficients"]
    if not set(coeffs).issubset(assignment):
        raise ValueError("assignment is missing variables used by relation")
    if any(type(assignment[k]) is not int for k in coeffs):
        raise ValueError("assignment values must be integers")
    lhs = sum(coeffs[k] * assignment[k] for k in coeffs)
    rhs = relation["rhs"]
    return {
        "==": lhs == rhs, "!=": lhs != rhs, "<=": lhs <= rhs,
        ">=": lhs >= rhs, "<": lhs < rhs, ">": lhs > rhs,
    }[relation["sense"]]


def _topological_order(candidates: Sequence[Mapping[str, Any]]) -> list[str]:
    by_id = {item["candidate_id"]: item for item in candidates}
    if len(by_id) != len(candidates):
        raise ValueError("duplicate candidate_id")
    for item in candidates:
        deps = item.get("depends_on", [])
        if not isinstance(deps, list) or len(deps) != len(set(deps)):
            raise ValueError("depends_on must be a unique list")
        missing = sorted(set(deps) - set(by_id))
        if missing:
            raise ValueError(f"unknown candidate dependencies: {missing}")
    visiting: set[str] = set()
    visited: set[str] = set()
    order: list[str] = []

    def visit(key: str) -> None:
        if key in visiting:
            raise ValueError("candidate dependency cycle")
        if key in visited:
            return
        visiting.add(key)
        for dep in sorted(by_id[key].get("depends_on", [])):
            visit(dep)
        visiting.remove(key)
        visited.add(key)
        order.append(key)

    for key in sorted(by_id):
        visit(key)
    return order


def screen_candidate_lemma(
    candidate: Mapping[str, Any],
    assignments: Sequence[Mapping[str, int]],
) -> dict[str, Any]:
    """Screen implication premises => conclusion on a finite supplied domain."""
    required = ("candidate_id", "problem_id", "statement", "proof_strategy")
    if any(not isinstance(candidate.get(k), str) or not candidate[k].strip() for k in required):
        raise ValueError("candidate requires nonempty identity, problem, statement, and strategy")
    premises = candidate.get("premises")
    conclusion = candidate.get("conclusion")
    if not isinstance(premises, list) or not premises or not isinstance(conclusion, Mapping):
        raise ValueError("candidate requires at least one premise and a conclusion relation")
    for relation in premises:
        _validate_relation(relation)
    _validate_relation(conclusion)
    counterexamples = []
    applicable = 0
    for index, assignment in enumerate(assignments):
        if not isinstance(assignment, Mapping):
            raise ValueError("each assignment must be a mapping")
        if all(_holds(premise, assignment) for premise in premises):
            applicable += 1
            if not _holds(conclusion, assignment):
                counterexamples.append({
                    "case_id": f"case-{index:06d}",
                    "assignment": dict(assignment),
                    "premises_hold": True,
                    "conclusion_holds": False,
                })
    if counterexamples:
        status = "REFUTED_WITHIN_DECLARED_DOMAIN"
    elif applicable:
        status = "SURVIVES_BOUNDED_SCREEN"
    else:
        status = "NO_APPLICABLE_CASES"
    return {
        "candidate_id": candidate["candidate_id"],
        "status": status,
        "tested_assignment_count": len(assignments),
        "premise_satisfying_case_count": applicable,
        "counterexample_count": len(counterexamples),
        "counterexamples": counterexamples,
        "interpretation": (
            "A counterexample refutes this encoded implication on the supplied domain only."
            if counterexamples else
            "No counterexample was found among applicable supplied assignments; this is not a proof."
        ),
    }


def plan_lemma_discovery(
    *,
    problem_id: str,
    target_statement: str,
    target_digest: str,
    candidates: Sequence[Mapping[str, Any]],
    assignments: Sequence[Mapping[str, int]] = (),
) -> dict[str, Any]:
    """Validate, screen, rank, and produce proof-obligation plans for proposed lemmas.

    Candidate statements and proof strategies are supplied by a researcher or
    upstream agent. Ranking is deterministic and uses declared priority plus
    finite-screen outcome; it is not a measure of mathematical truth or novelty.
    """
    if not isinstance(problem_id, str) or not problem_id.strip():
        raise ValueError("problem_id is required")
    if not isinstance(target_statement, str) or not target_statement.strip():
        raise ValueError("target_statement is required")
    if not isinstance(target_digest, str) or len(target_digest) != 64:
        raise ValueError("target_digest must be a 64-character SHA-256 hex digest")
    try:
        int(target_digest, 16)
    except ValueError as exc:
        raise ValueError("target_digest must be hexadecimal") from exc
    if not candidates:
        raise ValueError("at least one candidate lemma is required")

    normalized = []
    for item in candidates:
        if item.get("problem_id") != problem_id:
            raise ValueError("candidate problem_id does not match campaign")
        priority = item.get("declared_priority", 0)
        if type(priority) is not int or priority < 0:
            raise ValueError("declared_priority must be a nonnegative integer")
        obligations = item.get("proof_obligations", [])
        if not isinstance(obligations, list) or any(not isinstance(x, str) or not x.strip() for x in obligations):
            raise ValueError("proof_obligations must be a list of nonempty strings")
        normalized.append(dict(item))
    dependency_order = _topological_order(normalized)
    by_id = {item["candidate_id"]: item for item in normalized}
    screened = {key: screen_candidate_lemma(by_id[key], assignments) for key in dependency_order}

    plans = []
    for key in dependency_order:
        item = by_id[key]
        result = screened[key]
        steps = [
            "formalize_all_premises_and_conclusion",
            "resolve_declared_lemma_dependencies",
            "identify_required_definitions_and_assumptions",
            "construct_intermediate_sublemmas",
            "derive_conclusion_from_premises",
            "formalize_candidate_in_proof_assistant",
            "run_axiom_and_dependency_audit",
            "submit_for_independent_review",
        ]
        if result["status"] == "REFUTED_WITHIN_DECLARED_DOMAIN":
            disposition = "REVISE_OR_REJECT_CANDIDATE"
        elif result["status"] == "NO_APPLICABLE_CASES":
            disposition = "REQUIRES_DOMAIN_REFINEMENT"
        else:
            disposition = "ELIGIBLE_FOR_PROOF_ATTEMPT"
        plans.append({
            "candidate_id": key,
            "statement": item["statement"],
            "proof_strategy": item["proof_strategy"],
            "depends_on": sorted(item.get("depends_on", [])),
            "proof_obligations": list(item.get("proof_obligations", [])),
            "derivation_steps": steps,
            "bounded_screen": result,
            "disposition": disposition,
            "declared_priority": item.get("declared_priority", 0),
        })

    rank = {"ELIGIBLE_FOR_PROOF_ATTEMPT": 0, "REQUIRES_DOMAIN_REFINEMENT": 1,
            "REVISE_OR_REJECT_CANDIDATE": 2}
    plans.sort(key=lambda p: (rank[p["disposition"]], -p["declared_priority"], p["candidate_id"]))
    payload = {
        "schema": SCHEMA,
        "problem_id": problem_id,
        "target_statement": target_statement,
        "target_statement_sha256": target_digest,
        "candidate_count": len(plans),
        "dependency_order": dependency_order,
        "ranked_candidates": plans,
        "selected_candidate_ids": [p["candidate_id"] for p in plans
                                   if p["disposition"] == "ELIGIBLE_FOR_PROOF_ATTEMPT"],
        "governance": {
            "candidate_generation_source": "CALLER_SUPPLIED",
            "proof_constructed": False,
            "formal_verification_executed": False,
            "universal_validity_established": False,
            "millennium_solution_claim": False,
            "tectx_promotion": False,
            "human_review_required": True,
        },
        "limitations": [
            "The engine plans and screens supplied candidate lemmas; it does not invent mathematical statements.",
            "Finite-domain survival is not a proof and bounded counterexamples refute only the encoded implication on that domain.",
            "Candidate priority is caller-declared and does not measure truth, novelty, or importance.",
            "Derivation steps are a proof plan, not a completed derivation or Lean artifact.",
        ],
    }
    payload["campaign_sha256"] = _digest(payload)
    return payload
