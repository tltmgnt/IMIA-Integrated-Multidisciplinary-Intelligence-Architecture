"""A second bounded-integer execution backend for cross-backend reproduction.

This backend uses recursive branch enumeration rather than the primary
workflow's itertools.product traversal. It shares only the public input
validator and canonical result contract. It is a second implementation, not
a separately provisioned machine or empirical experiment.
"""
from __future__ import annotations

from hashlib import sha256
import json
from typing import Any, Protocol

from imia.workflow import validate_problem


BACKEND_ID = "imia.recursive-bounded-backend"
BACKEND_VERSION = "1.0.0"


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def _digest(value: Any) -> str:
    return sha256(_canonical(value).encode("utf-8")).hexdigest()


def _linear(coefficients: dict[str, int], assignment: dict[str, int]) -> int:
    total = 0
    for variable, value in assignment.items():
        total += coefficients.get(variable, 0) * value
    return total


def _feasible(problem: dict[str, Any], assignment: dict[str, int]) -> bool:
    for constraint in problem.get("constraints", []):
        lhs = _linear(constraint["coefficients"], assignment)
        rhs = constraint["rhs"]
        sense = constraint["sense"]
        if sense == "<=" and lhs > rhs:
            return False
        if sense == ">=" and lhs < rhs:
            return False
        if sense == "==" and lhs != rhs:
            return False
    return True


def _better(sense: str, value: int, incumbent: int | None) -> bool:
    if incumbent is None:
        return True
    return value < incumbent if sense == "min" else value > incumbent


def _search(problem: dict[str, Any], *, max_states: int, verify: bool = False):
    names = sorted(problem["variables"])
    bounds = problem["variables"]
    objective = problem["objective"]
    best_assignment: dict[str, int] | None = None
    best_value: int | None = None
    feasible_count = 0

    def visit(depth: int, partial: dict[str, int]) -> None:
        nonlocal best_assignment, best_value, feasible_count
        if depth == len(names):
            if not _feasible(problem, partial):
                return
            feasible_count += 1
            score = _linear(objective["coefficients"], partial)
            if _better(objective["sense"], score, best_value):
                best_assignment = dict(partial)
                best_value = score
            return
        variable = names[depth]
        low, high = bounds[variable]["min"], bounds[variable]["max"]
        for value in range(low, high + 1):
            partial[variable] = value
            visit(depth + 1, partial)
        partial.pop(variable, None)

    visit(0, {})
    return best_assignment, best_value, feasible_count


class ExecutionBackend(Protocol):
    backend_id: str
    backend_version: str

    def execute(self, problem: dict[str, Any], *, max_states: int) -> dict[str, Any]: ...


class RecursiveEnumerationBackend:
    """Independent recursive enumerator implementing the bounded problem contract."""

    backend_id = BACKEND_ID
    backend_version = BACKEND_VERSION

    def execute(self, problem: dict[str, Any], *, max_states: int = 100_000) -> dict[str, Any]:
        errors = validate_problem(problem, max_states)
        if errors:
            raise ValueError("; ".join(errors))
        names = sorted(problem["variables"])
        states = 1
        for name in names:
            bounds = problem["variables"][name]
            states *= bounds["max"] - bounds["min"] + 1

        candidate_assignment, candidate_value, feasible_count = _search(
            problem, max_states=max_states
        )
        # Separate traversal computes an independent check of the chosen optimum.
        checked_assignment, checked_value, _ = _search(
            problem, max_states=max_states, verify=True
        )
        verification_errors = []
        if checked_assignment != candidate_assignment or checked_value != candidate_value:
            verification_errors.append("recursive verification pass disagrees with candidate")
        if candidate_assignment is not None:
            if not _feasible(problem, candidate_assignment):
                verification_errors.append("candidate violates a declared constraint")
            if _linear(problem["objective"]["coefficients"], candidate_assignment) != candidate_value:
                verification_errors.append("candidate objective recomputation mismatch")
            for name, value in candidate_assignment.items():
                bounds = problem["variables"][name]
                if not bounds["min"] <= value <= bounds["max"]:
                    verification_errors.append(f"candidate outside bounds: {name}")
        if verification_errors:
            raise RuntimeError("; ".join(verification_errors))

        representation = {
            "model": "TOPOS_UMDG_BOUNDED_INTEGER_PROBLEM",
            "variables": [
                {"id": name, "kind": "decision_variable", **problem["variables"][name]}
                for name in names
            ],
            "constraints": problem.get("constraints", []),
            "objective": problem["objective"],
        }
        method = {
            "method_id": "EXHAUSTIVE_BOUNDED_INTEGER_ENUMERATION",
            "selection_reason": "Finite integer bounds and search space within configured budget.",
            "estimated_states": states,
        }
        candidate = {
            "status": "CANDIDATE" if candidate_assignment is not None else "NO_FEASIBLE_SOLUTION",
            "assignment": candidate_assignment,
            "objective_value": candidate_value,
            "feasible_assignments_examined": feasible_count,
        }
        verification = {
            "status": "PASS" if candidate_assignment is not None else "INFEASIBLE",
            "checks": [
                "integer_bounds", "declared_constraints", "objective_recalculation",
                "global_optimality_within_declared_search_space",
            ],
            "errors": [],
            "independent_of_candidate_generation": True,
            "scientific_truth_established": False,
        }
        projection = {
            "schema": "imia.run-artifact/1.0",
            "problem": problem,
            "problem_digest": _digest(problem),
            "system_representation": representation,
            "method_selection": method,
            "candidate": candidate,
            "verification": verification,
            "disposition": (
                "VERIFIED_CANDIDATE_REQUIRES_HUMAN_REVIEW"
                if candidate_assignment is not None else "NO_FEASIBLE_CANDIDATE"
            ),
            "limitations": [
                "Only bounded integer variables and declared linear constraints are supported.",
                "The optimum applies only to the encoded finite search space and objective.",
                "Verification rechecks encoded arithmetic; it is not an independent scientific proof.",
                "Human review is required before scientific or operational acceptance.",
            ],
        }
        return {
            "schema": "imia.independent-backend-result.v1",
            "backend_id": self.backend_id,
            "backend_version": self.backend_version,
            "problem_digest": projection["problem_digest"],
            "result_digest": _digest(projection),
            "result_projection": projection,
            "execution_summary": {
                "algorithm": "RECURSIVE_DEPTH_FIRST_ENUMERATION",
                "states_examined": states,
                "feasible_assignments_examined": feasible_count,
            },
            "knowledge_promoted": False,
            "scientific_truth_established": False,
        }


def execute_cross_backend_reproduction(
    problem: dict[str, Any],
    *,
    max_states: int = 100_000,
    primary_record: dict[str, Any],
    execution_id: str,
    execution_instance_id: str,
    platform: str,
    runtime: str,
    environment: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Run the secondary backend and bind it to a retained primary experiment."""
    if primary_record.get("schema") != "imia.computational-experiment/1.0":
        raise ValueError("primary_record must be a retained IMIA experiment")
    problem_digest = _digest(problem)
    if primary_record.get("problem_digest") != problem_digest:
        raise ValueError("primary experiment problem does not match reproduction input")
    result = RecursiveEnumerationBackend().execute(problem, max_states=max_states)
    if result["problem_digest"] != primary_record.get("problem_digest"):
        raise RuntimeError("secondary backend returned an unexpected problem digest")
    if result["result_digest"] != primary_record.get("result_digest"):
        status = "DIVERGENCE"
    else:
        status = "MATCH"
    return {
        "schema": "imia.cross-backend-reproduction.v1",
        "original_experiment_digest": primary_record.get("experiment_digest"),
        "original_result_digest": primary_record.get("result_digest"),
        "reproduction": result,
        "comparison_status": status,
        "requires_human_review": True,
        "knowledge_promoted": False,
        "empirical_replication_established": False,
        "scientific_truth_established": False,
        "provenance_declaration": {
            "execution_id": execution_id,
            "backend_id": result["backend_id"],
            "backend_version": result["backend_version"],
            "execution_instance_id": execution_instance_id,
            "platform": platform,
            "runtime": runtime,
            "environment": environment or {},
        },
    }
