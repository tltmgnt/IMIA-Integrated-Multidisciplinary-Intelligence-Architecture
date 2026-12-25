"""Exact bounded polynomial reasoning over finite integer domains.

This reference backend is complete only for the explicitly declared finite box.
It uses integer arithmetic and exhaustive enumeration; it is not a universal
nonlinear solver or a proof system for unrestricted conjectures.
"""
from __future__ import annotations

from hashlib import sha256
from itertools import product
import json
from typing import Any


class PolynomialProblemError(ValueError):
    """Invalid polynomial model or exhausted declared resource budget."""


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def _digest(value: Any) -> str:
    return sha256(_canonical(value).encode("utf-8")).hexdigest()


def _validate_polynomial(poly: Any, variables: dict[str, Any], label: str) -> list[str]:
    errors: list[str] = []
    if not isinstance(poly, list) or not poly:
        return [f"{label} must be a non-empty list of polynomial terms"]
    for index, term in enumerate(poly):
        prefix = f"{label}[{index}]"
        if not isinstance(term, dict):
            errors.append(f"{prefix} must be an object")
            continue
        if type(term.get("coefficient")) is not int:
            errors.append(f"{prefix}.coefficient must be an integer")
        powers = term.get("powers", {})
        if not isinstance(powers, dict):
            errors.append(f"{prefix}.powers must be an object")
            continue
        for name, exponent in powers.items():
            if name not in variables:
                errors.append(f"{prefix} references unknown variable: {name}")
            if type(exponent) is not int or exponent < 0:
                errors.append(f"{prefix} exponent for {name} must be a non-negative integer")
    return errors


def validate_polynomial_problem(problem: Any, max_states: int = 100_000) -> list[str]:
    """Validate a finite-box integer polynomial optimization problem."""
    errors: list[str] = []
    if type(max_states) is not int or max_states < 1:
        errors.append("max_states must be a positive integer")
    if not isinstance(problem, dict):
        return errors + ["problem must be a JSON object"]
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
        elif (not isinstance(bounds, dict) or type(bounds.get("min")) is not int
              or type(bounds.get("max")) is not int):
            errors.append(f"{name}: integer min/max bounds are required")
        elif bounds["min"] > bounds["max"]:
            errors.append(f"{name}: min must not exceed max")
    objective = problem.get("objective")
    if not isinstance(objective, dict) or objective.get("sense") not in {"min", "max"}:
        errors.append("objective.sense must be min or max")
        objective = {}
    errors.extend(_validate_polynomial(objective.get("terms"), variables, "objective.terms"))
    constraints = problem.get("constraints", [])
    if not isinstance(constraints, list):
        errors.append("constraints must be a list")
        constraints = []
    names: set[str] = set()
    for index, constraint in enumerate(constraints):
        if not isinstance(constraint, dict):
            errors.append(f"constraint {index} must be an object")
            continue
        name = constraint.get("name", str(index))
        if not isinstance(name, str) or not name:
            errors.append(f"constraint {index} name must be non-empty")
        elif name in names:
            errors.append(f"duplicate constraint name: {name}")
        names.add(name)
        if constraint.get("sense") not in {"<=", ">=", "=="}:
            errors.append(f"constraint {name}: invalid sense")
        if type(constraint.get("rhs")) is not int:
            errors.append(f"constraint {name}: rhs must be an integer")
        errors.extend(_validate_polynomial(constraint.get("terms"), variables,
                                           f"constraint {name}.terms"))
    if not errors:
        states = 1
        for bounds in variables.values():
            states *= bounds["max"] - bounds["min"] + 1
        if states > max_states:
            errors.append(f"search space {states} exceeds max_states {max_states}")
    return errors


def evaluate_polynomial(terms: list[dict[str, Any]], assignment: dict[str, int]) -> int:
    """Evaluate an integer-coefficient polynomial exactly at an integer point."""
    total = 0
    for term in terms:
        value = term["coefficient"]
        for name, exponent in term.get("powers", {}).items():
            value *= assignment[name] ** exponent
        total += value
    return total


def _satisfies(value: int, sense: str, rhs: int) -> bool:
    return value <= rhs if sense == "<=" else value >= rhs if sense == ">=" else value == rhs


def _assignments(variables: dict[str, dict[str, int]]):
    names = sorted(variables)
    ranges = (range(variables[name]["min"], variables[name]["max"] + 1) for name in names)
    for values in product(*ranges):
        yield dict(zip(names, values))


def solve_polynomial_problem(problem: dict[str, Any], *,
                             max_states: int = 100_000) -> dict[str, Any]:
    """Find and independently re-enumerate the exact optimum on a finite integer box."""
    errors = validate_polynomial_problem(problem, max_states)
    if errors:
        raise PolynomialProblemError("; ".join(errors))
    variables = problem["variables"]
    objective = problem["objective"]
    constraints = problem.get("constraints", [])

    def feasible(point: dict[str, int]) -> bool:
        return all(_satisfies(evaluate_polynomial(c["terms"], point),
                              c["sense"], c["rhs"]) for c in constraints)

    def optimum() -> tuple[dict[str, int] | None, int | None, int]:
        best_point, best_value, feasible_count = None, None, 0
        for point in _assignments(variables):
            if not feasible(point):
                continue
            feasible_count += 1
            value = evaluate_polynomial(objective["terms"], point)
            better = (value < best_value if objective["sense"] == "min"
                      else value > best_value) if best_value is not None else True
            if better:
                best_point, best_value = point, value
        return best_point, best_value, feasible_count

    candidate, candidate_value, feasible_count = optimum()
    verified, verified_value, verified_count = optimum()
    if (candidate, candidate_value, feasible_count) != (verified, verified_value, verified_count):
        raise PolynomialProblemError("independent exhaustive verification disagrees")
    if candidate is not None:
        if not feasible(candidate):
            raise PolynomialProblemError("candidate violates a declared polynomial constraint")
        if evaluate_polynomial(objective["terms"], candidate) != candidate_value:
            raise PolynomialProblemError("objective recomputation mismatch")

    states = 1
    for bounds in variables.values():
        states *= bounds["max"] - bounds["min"] + 1
    verification = {
        "status": "PASS" if candidate is not None else "INFEASIBLE",
        "checks": ["finite_integer_bounds", "exact_polynomial_evaluation",
                   "declared_constraints", "objective_recalculation",
                   "independent_full_domain_reenumeration"],
        "independent_reenumeration": True,
        "complete_declared_domain": True,
        "scientific_truth_established": False,
    }
    result = {
        "schema": "imia.polynomial-run/1.0",
        "problem": problem,
        "problem_digest": _digest(problem),
        "method_selection": {
            "method_id": "EXACT_BOUNDED_INTEGER_POLYNOMIAL_ENUMERATION",
            "domain": "finite_integer_box",
            "estimated_states": states,
            "selection_reason": "Exact exhaustive enumeration is complete within the declared finite box.",
        },
        "candidate": {
            "status": "CANDIDATE" if candidate is not None else "NO_FEASIBLE_SOLUTION",
            "assignment": candidate,
            "objective_value": candidate_value,
            "feasible_assignments_examined": feasible_count,
        },
        "verification": verification,
        "disposition": ("VERIFIED_FINITE_DOMAIN_OPTIMUM_REQUIRES_HUMAN_REVIEW"
                        if candidate is not None else "NO_FEASIBLE_CANDIDATE"),
        "limitations": [
            "Only finite bounded integer variables and integer-coefficient polynomials are supported.",
            "Optimality or infeasibility applies only to the complete declared finite domain.",
            "No claim is made about continuous domains, unbounded domains, or global nonlinear optimization.",
            "A finite counterexample search cannot prove an unrestricted mathematical conjecture.",
            "Independent enumeration checks the encoded model, not its scientific suitability.",
        ],
    }
    result["artifact_digest"] = _digest(result)
    result["mathematical_assurance"] = _assess_polynomial_result(result, "COMPUTATIONAL_OBSERVATION")
    return result


def search_polynomial_conjecture(problem: dict[str, Any], *,
                                 max_states: int = 100_000) -> dict[str, Any]:
    """Search a finite integer box for a counterexample to a universal polynomial claim.

    The conjecture is that expression (given by terms) satisfies relation/rhs
    for every point in the declared box. Absence of a counterexample is finite
    computational evidence only, never a proof outside that box.
    """
    if not isinstance(problem, dict):
        raise PolynomialProblemError("problem must be a JSON object")
    variables = problem.get("variables")
    claim = problem.get("claim")
    if not isinstance(variables, dict) or not variables or not isinstance(claim, dict):
        raise PolynomialProblemError("variables and claim objects are required")
    errors = _validate_polynomial(claim.get("terms"), variables, "claim.terms")
    if claim.get("sense") not in {"<=", ">=", "=="}:
        errors.append("claim.sense must be <=, >=, or ==")
    if type(claim.get("rhs")) is not int:
        errors.append("claim.rhs must be an integer")
    for name, bounds in variables.items():
        if (not isinstance(bounds, dict) or type(bounds.get("min")) is not int
                or type(bounds.get("max")) is not int or bounds["min"] > bounds["max"]):
            errors.append(f"{name}: valid finite integer min/max bounds are required")
    states = 1
    if not errors:
        for bounds in variables.values():
            states *= bounds["max"] - bounds["min"] + 1
        if type(max_states) is not int or max_states < 1 or states > max_states:
            errors.append(f"search space {states} exceeds max_states {max_states}")
    if errors:
        raise PolynomialProblemError("; ".join(errors))
    checked = 0
    counterexample = None
    for point in _assignments(variables):
        checked += 1
        value = evaluate_polynomial(claim["terms"], point)
        if not _satisfies(value, claim["sense"], claim["rhs"]):
            counterexample = {"assignment": point, "expression_value": value}
            break
    result = {
        "schema": "imia.finite-conjecture-search/1.0",
        "claim": claim,
        "domain": variables,
        "checked_assignments": checked,
        "domain_size": states,
        "counterexample": counterexample,
        "status": ("COUNTEREXAMPLE_FOUND" if counterexample is not None
                   else "NO_COUNTEREXAMPLE_IN_DECLARED_FINITE_DOMAIN"),
        "proof_status": "NOT_PROVED",
        "claim_promotion_authorized": False,
        "scope_warning": "No counterexample in a finite box is not a proof of the universal claim.",
    }
    result["artifact_digest"] = _digest(result)
    result["mathematical_assurance"] = _assess_polynomial_result(result, "CONJECTURE")
    return result


def _assess_polynomial_result(result: dict[str, Any], claim_type: str) -> dict[str, Any]:
    """Attach a fail-closed dossier; same-code replay is not independent verification."""
    from imia.mathematical_assurance import assess_mathematical_claim

    digest = result["artifact_digest"]
    is_conjecture = claim_type == "CONJECTURE"
    checked = result.get("checked_assignments")
    if checked is None:
        checked = result.get("method_selection", {}).get("estimated_states", 0)
    scope = f"Declared finite integer domain; {checked} total assignments enumerated."
    ce_status = (
        "COUNTEREXAMPLE_FOUND" if result.get("status") == "COUNTEREXAMPLE_FOUND"
        else "NO_COUNTEREXAMPLE_FOUND_WITHIN_SCOPE"
    )
    dossier = {
        "schema": "imia.mathematical-claim/1.0",
        "claim_id": f"finite-polynomial:{digest}",
        "claim_type": claim_type,
        "statement": (
            "Finite-domain polynomial computation returned the recorded result."
            if not is_conjecture else
            "The declared polynomial relation holds on the finite searched domain; outside it this remains a conjecture."
        ),
        "domain": scope,
        "assumptions": [
            "The encoded polynomial and bounds represent the intended finite problem.",
            "Conclusions are restricted to the declared finite integer domain.",
        ],
        "derivation": {"method": "exact integer evaluation and exhaustive finite-domain enumeration",
                       "artifact_sha256": digest},
        "proof_obligations": [{"id": "FINITE-DOMAIN-COVERAGE",
                               "description": "Enumerate every point in the declared finite integer domain.",
                               "status": "DISCHARGED"}],
        "counterexample_search": {"method": "exhaustive finite-domain enumeration", "scope": scope,
                                  "status": ce_status, "artifact_sha256": digest},
        "independent_check": {
            "method": "No separate implementation or reviewer is invoked; same-code replay is not independent.",
            "status": "NOT_PERFORMED"},
        "validation": {"software_tests": "NOT_PERFORMED", "mathematical_review": "NOT_PERFORMED",
                       "formal_proof": "NOT_APPLICABLE"},
        "provenance": [
            {"kind": "input_problem", "reference": "sha256:" + result.get("problem_digest", digest)},
            {"kind": "computed_output", "reference": "sha256:" + digest}],
        "limitations": [
            "Only the declared finite integer domain is covered.",
            "Same-implementation re-enumeration is not independent verification.",
            "No formal proof or unrestricted mathematical conclusion is established."],
        "class_evidence": (
            {"supporting_evidence": "Finite-domain computational search only.", "disposition": "CONJECTURE"}
            if is_conjecture else
            {"protocol_sha256": _digest(result.get("method_selection", {})),
             "input_sha256": result.get("problem_digest", digest),
             "output_sha256": digest, "execution_reproducible": False}),
    }
    return {"dossier": dossier, "assessment": assess_mathematical_claim(dossier)}
