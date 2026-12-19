"""Deterministic end-to-end workflow for bounded integer optimization."""
from __future__ import annotations

import json
import os
import tempfile
from datetime import datetime, timezone
from hashlib import sha256
from itertools import product
from pathlib import Path
from typing import Any


class WorkflowError(ValueError):
    """Invalid problem or execution-budget violation."""

def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)

def _digest(value: Any) -> str:
    return sha256(_canonical(value).encode("utf-8")).hexdigest()

def validate_problem(problem: dict[str, Any], max_states: int = 100_000) -> list[str]:
    errors = []
    if type(max_states) is not int or max_states < 1:
        errors.append("max_states must be a positive integer")
    if not isinstance(problem, dict):
        return ["problem must be a JSON object"]
    for field in ("problem_id", "title"):
        if not isinstance(problem.get(field), str) or not problem[field].strip():
            errors.append(f"{field} must be a non-empty string")
    variables = problem.get("variables")
    if not isinstance(variables, dict) or not variables:
        errors.append("variables must be a non-empty object")
        variables = {}
    for name, bounds in variables.items():
        if not isinstance(name, str) or not name:
            errors.append("variable names must be non-empty strings")
        elif not isinstance(bounds, dict) or type(bounds.get("min")) is not int or type(bounds.get("max")) is not int:
            errors.append(f"{name}: integer min/max bounds are required")
        elif bounds["min"] > bounds["max"]:
            errors.append(f"{name}: min must not exceed max")
    objective = problem.get("objective")
    if not isinstance(objective, dict) or objective.get("sense") not in {"min", "max"}:
        errors.append("objective.sense must be min or max")
        objective = {}
    coeffs = objective.get("coefficients", {})
    if not isinstance(coeffs, dict) or not coeffs:
        errors.append("objective.coefficients must be a non-empty object")
    else:
        for name, coefficient in coeffs.items():
            if name not in variables:
                errors.append(f"objective references unknown variable: {name}")
            if type(coefficient) is not int:
                errors.append(f"objective coefficient for {name} must be an integer")
    constraints = problem.get("constraints", [])
    if not isinstance(constraints, list):
        errors.append("constraints must be a list")
        constraints = []
    seen = set()
    for i, c in enumerate(constraints):
        if not isinstance(c, dict):
            errors.append(f"constraint {i} must be an object")
            continue
        name = c.get("name", str(i))
        if not isinstance(name, str) or not name:
            errors.append(f"constraint {i}: name must be non-empty")
        else:
            if name in seen:
                errors.append(f"duplicate constraint name: {name}")
            seen.add(name)
        if c.get("sense") not in {"<=", ">=", "=="}:
            errors.append(f"constraint {name}: invalid sense")
        if type(c.get("rhs")) is not int:
            errors.append(f"constraint {name}: rhs must be an integer")
        cc = c.get("coefficients", {})
        if not isinstance(cc, dict):
            errors.append(f"constraint {name}: coefficients must be an object")
            continue
        for var, coefficient in cc.items():
            if var not in variables:
                errors.append(f"constraint {name} references unknown variable: {var}")
            if type(coefficient) is not int:
                errors.append(f"constraint {name}: coefficient for {var} must be an integer")
    if not errors:
        states = 1
        for b in variables.values():
            states *= b["max"] - b["min"] + 1
        if states > max_states:
            errors.append(f"search space {states} exceeds max_states {max_states}")
    return errors

def _linear_value(coefficients, assignment):
    return sum(coefficients.get(k, 0) * v for k, v in assignment.items())

def _satisfies(value, sense, rhs):
    return value <= rhs if sense == "<=" else value >= rhs if sense == ">=" else value == rhs

def run_problem(problem: dict[str, Any], *, max_states: int = 100_000) -> dict[str, Any]:
    """Register, select a method, generate a candidate, verify, and audit."""
    errors = validate_problem(problem, max_states)
    if errors:
        raise WorkflowError("; ".join(errors))
    variables = problem["variables"]
    names = sorted(variables)
    state_count = 1
    for n in names:
        state_count *= variables[n]["max"] - variables[n]["min"] + 1
    method = {"method_id": "EXHAUSTIVE_BOUNDED_INTEGER_ENUMERATION",
              "selection_reason": "Finite integer bounds and search space within configured budget.",
              "estimated_states": state_count}
    objective = problem["objective"]
    best, best_value, feasible_count = None, None, 0
    for values in product(*(range(variables[n]["min"], variables[n]["max"] + 1) for n in names)):
        assignment = dict(zip(names, values))
        if not all(_satisfies(_linear_value(c["coefficients"], assignment), c["sense"], c["rhs"])
                   for c in problem.get("constraints", [])):
            continue
        feasible_count += 1
        value = _linear_value(objective["coefficients"], assignment)
        if best_value is None or (value < best_value if objective["sense"] == "min" else value > best_value):
            best, best_value = assignment, value
    candidate = {"status": "CANDIDATE" if best is not None else "NO_FEASIBLE_SOLUTION",
                 "assignment": best, "objective_value": best_value,
                 "feasible_assignments_examined": feasible_count}
    verify_errors = []
    # Re-enumerate in a separate verification pass; do not trust the generation summary.
    verified_best, verified_value = None, None
    for values in product(*(range(variables[n]["min"], variables[n]["max"] + 1) for n in names)):
        assignment = dict(zip(names, values))
        if not all(_satisfies(_linear_value(c["coefficients"], assignment), c["sense"], c["rhs"])
                   for c in problem.get("constraints", [])):
            continue
        value = _linear_value(objective["coefficients"], assignment)
        if verified_value is None or (value < verified_value if objective["sense"] == "min" else value > verified_value):
            verified_best, verified_value = assignment, value
    if verified_best != best or verified_value != best_value:
        verify_errors.append("independent exhaustive optimum check disagrees with candidate")
    if best is not None:
        for c in problem.get("constraints", []):
            if not _satisfies(_linear_value(c["coefficients"], best), c["sense"], c["rhs"]):
                verify_errors.append(f"candidate violates {c['name']}")
        if _linear_value(objective["coefficients"], best) != best_value:
            verify_errors.append("objective recomputation mismatch")
        for n, value in best.items():
            if not variables[n]["min"] <= value <= variables[n]["max"]:
                verify_errors.append(f"candidate outside bounds: {n}")
    verification = {"status": "PASS" if best is not None and not verify_errors else
                    "INFEASIBLE" if best is None and verified_best is None and not verify_errors else "FAIL",
                    "checks": ["integer_bounds", "declared_constraints", "objective_recalculation",
                               "global_optimality_within_declared_search_space"],
                    "errors": verify_errors, "independent_of_candidate_generation": True,
                    "scientific_truth_established": False}
    if verify_errors:
        raise WorkflowError("; ".join(verify_errors))
    now = datetime.now(timezone.utc).isoformat()
    representation = {"model": "TOPOS_UMDG_BOUNDED_INTEGER_PROBLEM",
        "variables": [{"id": n, "kind": "decision_variable", **variables[n]} for n in names],
        "constraints": problem.get("constraints", []), "objective": objective}
    events, previous = [], "0" * 64
    for kind, payload in [("PROBLEM_REGISTERED", {"problem_digest": _digest(problem),
                              "representation_digest": _digest(representation)}),
                          ("METHOD_SELECTED", method), ("CANDIDATE_GENERATED", candidate),
                          ("CANDIDATE_VERIFIED", verification)]:
        event = {"sequence": len(events)+1, "timestamp": now, "event_type": kind,
                 "payload": payload, "previous_digest": previous}
        event["event_digest"] = _digest(event)
        previous = event["event_digest"]
        events.append(event)
    result = {"schema": "imia.run-artifact/1.0", "run_id": _digest({"problem": problem, "timestamp": now})[:20],
        "created_at": now, "problem": problem, "problem_digest": _digest(problem),
        "system_representation": representation, "method_selection": method, "candidate": candidate,
        "verification": verification, "audit": {"events": events, "head_digest": previous},
        "disposition": "VERIFIED_CANDIDATE_REQUIRES_HUMAN_REVIEW" if best is not None else "NO_FEASIBLE_CANDIDATE",
        "limitations": ["Only bounded integer variables and declared linear constraints are supported.",
        "The optimum applies only to the encoded finite search space and objective.",
        "Verification rechecks encoded arithmetic; it is not an independent scientific proof.",
        "Human review is required before scientific or operational acceptance."]}
    result["artifact_digest"] = _digest(result)
    return result

def save_artifact(result: dict[str, Any], path: str | Path) -> Path:
    """Atomically save a canonical JSON run artifact."""
    dest = Path(path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(prefix=dest.name + ".", suffix=".tmp", dir=dest.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            stream.write(_canonical(result) + "\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp, dest)
    except Exception:
        try: os.unlink(temp)
        except FileNotFoundError: pass
        raise
    return dest
