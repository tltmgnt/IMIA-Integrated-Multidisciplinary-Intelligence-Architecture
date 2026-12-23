"""Bounded counterexample search for universal linear-integer claims.

The engine exhaustively searches a caller-declared finite integer domain. A found
witness falsifies the encoded claim under the encoded assumptions. No witness
within the declared bounds is not a proof of an unbounded theorem.
"""
from __future__ import annotations

from hashlib import sha256
from itertools import product
import json
from typing import Any, Mapping


ASSUMPTION_SENSES = {"<=", ">=", "=="}
CLAIM_SENSES = {"<=", ">=", "==", "<", ">"}


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def _digest(value: Any) -> str:
    return sha256(_canonical(value).encode("utf-8")).hexdigest()


def _linear_value(coefficients: Mapping[str, int], assignment: Mapping[str, int]) -> int:
    return sum(coefficient * assignment[name] for name, coefficient in coefficients.items())


def _holds(value: int, sense: str, rhs: int) -> bool:
    return {
        "<=": value <= rhs,
        ">=": value >= rhs,
        "==": value == rhs,
        "<": value < rhs,
        ">": value > rhs,
    }[sense]


def _validate_linear_relation(
    relation: Any, variables: Mapping[str, Any], *, claim: bool, label: str
) -> None:
    allowed = CLAIM_SENSES if claim else ASSUMPTION_SENSES
    if not isinstance(relation, Mapping):
        raise ValueError(f"{label} must be an object")
    if relation.get("sense") not in allowed:
        raise ValueError(f"{label}.sense is unsupported")
    if type(relation.get("rhs")) is not int:
        raise ValueError(f"{label}.rhs must be an integer")
    coefficients = relation.get("coefficients")
    if not isinstance(coefficients, Mapping) or not coefficients:
        raise ValueError(f"{label}.coefficients must be a non-empty object")
    for name, coefficient in coefficients.items():
        if name not in variables:
            raise ValueError(f"{label} references unknown variable: {name}")
        if type(coefficient) is not int:
            raise ValueError(f"{label} coefficient for {name} must be an integer")


def search_counterexamples(
    specification: Mapping[str, Any], *, max_states: int = 100_000
) -> dict[str, Any]:
    """Search for assignments satisfying assumptions and falsifying a claim.

    Specification:
      claim_id, variables{name:{min,max}}, assumptions[{coefficients,sense,rhs}],
      claim{coefficients,sense,rhs}.

    The claim is interpreted universally over the finite domain satisfying all
    assumptions. The engine reports at most the first witness in sorted variable
    order, while counting examined states. Search budget exhaustion is explicit.
    """
    if not isinstance(specification, Mapping):
        raise ValueError("specification must be an object")
    if type(max_states) is not int or max_states < 1:
        raise ValueError("max_states must be a positive integer")
    claim_id = specification.get("claim_id")
    if not isinstance(claim_id, str) or not claim_id.strip():
        raise ValueError("claim_id must be a non-empty string")
    variables = specification.get("variables")
    if not isinstance(variables, Mapping) or not variables:
        raise ValueError("variables must be a non-empty object")
    normalized = {}
    for name, bounds in variables.items():
        if not isinstance(name, str) or not name.strip():
            raise ValueError("variable names must be non-empty strings")
        if not isinstance(bounds, Mapping) or type(bounds.get("min")) is not int or type(bounds.get("max")) is not int:
            raise ValueError(f"{name}: integer min/max bounds required")
        if bounds["min"] > bounds["max"]:
            raise ValueError(f"{name}: min must not exceed max")
        normalized[name] = {"min": bounds["min"], "max": bounds["max"]}
    assumptions = specification.get("assumptions", [])
    if not isinstance(assumptions, list):
        raise ValueError("assumptions must be a list")
    for index, assumption in enumerate(assumptions):
        _validate_linear_relation(assumption, normalized, claim=False, label=f"assumptions[{index}]")
    claim = specification.get("claim")
    _validate_linear_relation(claim, normalized, claim=True, label="claim")

    names = sorted(normalized)
    total_states = 1
    for name in names:
        total_states *= normalized[name]["max"] - normalized[name]["min"] + 1
    searched = min(total_states, max_states)
    witness = None
    satisfying_assumptions = 0
    examined = 0
    for values in product(*(range(normalized[n]["min"], normalized[n]["max"] + 1) for n in names)):
        if examined >= max_states:
            break
        examined += 1
        assignment = dict(zip(names, values))
        if not all(
            _holds(_linear_value(a["coefficients"], assignment), a["sense"], a["rhs"])
            for a in assumptions
        ):
            continue
        satisfying_assumptions += 1
        claim_value = _linear_value(claim["coefficients"], assignment)
        if not _holds(claim_value, claim["sense"], claim["rhs"]):
            witness = {
                "assignment": assignment,
                "claim_lhs": claim_value,
                "claim_relation": claim["sense"],
                "claim_rhs": claim["rhs"],
                "assumptions_satisfied": True,
            }
            break

    # A configured budget smaller than the full finite domain is explicitly
    # incomplete, even when an early witness is retained as provisional data.
    complete = total_states <= max_states
    if not complete:
        status = "SEARCH_INCOMPLETE"
        interpretation = ("The state budget ended before the declared finite domain was exhausted; "
                          "a provisional witness is retained if one was encountered.")
    elif witness is not None:
        status = "COUNTEREXAMPLE_FOUND"
        interpretation = "The witness falsifies the encoded claim under the encoded assumptions."
    elif complete:
        status = "NO_COUNTEREXAMPLE_WITHIN_BOUNDS"
        interpretation = "Exhaustive finite search found no witness in this declared domain; no unbounded theorem is proved."
    else:
        status = "SEARCH_INCOMPLETE"
        interpretation = "The state budget ended before the declared finite domain was exhausted."

    result = {
        "schema": "imia.bounded-counterexample/1.0",
        "claim_id": claim_id,
        "status": status,
        "domain": normalized,
        "assumptions": [dict(a) for a in assumptions],
        "claim": dict(claim),
        "search": {
            "states_in_domain": total_states,
            "states_examined": examined,
            "max_states": max_states,
            "complete": complete,
            "assignments_satisfying_assumptions_examined": satisfying_assumptions,
        },
        "counterexample": witness,
        "interpretation": interpretation,
        "governance": {
            "claim_rejected_automatically": False,
            "scientific_acceptance": "NOT_EVALUATED",
            "proof_of_unbounded_claim": False,
            "expert_review_required": True,
        },
    }
    result["result_digest"] = _digest(result)
    return result


def verify_counterexample_result(result: Mapping[str, Any]) -> dict[str, Any]:
    """Check result integrity and independently re-evaluate a reported witness."""
    if not isinstance(result, Mapping):
        return {"valid": False, "errors": ["result must be an object"]}
    payload = dict(result)
    claimed_digest = payload.pop("result_digest", None)
    errors = []
    try:
        if not isinstance(claimed_digest, str) or _digest(payload) != claimed_digest:
            errors.append("result digest mismatch")
    except (TypeError, ValueError):
        errors.append("result is not canonical JSON")
    witness = result.get("counterexample")
    if witness is not None:
        if not isinstance(witness, Mapping) or not isinstance(witness.get("assignment"), Mapping):
            errors.append("counterexample witness malformed")
        else:
            domain = result.get("domain", {})
            assignment = witness["assignment"]
            if not isinstance(domain, Mapping) or set(assignment) != set(domain):
                errors.append("witness variables do not match declared domain")
            else:
                for name, bounds in domain.items():
                    value = assignment[name]
                    if (not isinstance(bounds, Mapping) or type(value) is not int
                            or not bounds.get("min") <= value <= bounds.get("max")):
                        errors.append(f"witness variable outside domain: {name}")
                try:
                    assumptions = result.get("assumptions")
                    claim = result.get("claim")
                    if not isinstance(assumptions, list) or not isinstance(claim, Mapping):
                        errors.append("claim contract missing")
                    elif not errors:
                        assumptions_hold = all(
                            _holds(_linear_value(a["coefficients"], assignment), a["sense"], a["rhs"])
                            for a in assumptions
                        )
                        claim_holds = _holds(_linear_value(claim["coefficients"], assignment),
                                             claim["sense"], claim["rhs"])
                        if not assumptions_hold:
                            errors.append("witness does not satisfy declared assumptions")
                        if claim_holds:
                            errors.append("witness does not falsify declared claim")
                except (KeyError, TypeError, ValueError):
                    errors.append("claim contract is malformed")
    elif result.get("status") == "COUNTEREXAMPLE_FOUND":
        errors.append("counterexample status has no witness")
    return {"valid": not errors, "errors": errors, "result_digest": claimed_digest,
            "witness_present": witness is not None}
