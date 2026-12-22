"""Canonical coefficient-function and normalized-list representations.

The semantic canonical representation is the full coefficient function of a
Polynomial Int object. A finite list is normalized by deleting trailing
zeros; this module does not claim Lean has proved the list-normalizer bridge.
"""
from imia.bounded_discovery import digest

MAX_COEFFICIENTS = 256
MAX_ABS_COEFFICIENT = 10**9


def normalize_coefficients(values):
    if not isinstance(values, (list, tuple)):
        raise ValueError("coefficient list required")
    if len(values) > MAX_COEFFICIENTS:
        raise ValueError("coefficient count limit exceeded")
    if any(type(value) is not int or abs(value) > MAX_ABS_COEFFICIENT
           for value in values):
        raise ValueError("integer coefficient or magnitude limit violated")
    result = list(values)
    while result and result[-1] == 0:
        result.pop()
    return result


def construct_canonical_artifact(coefficients):
    normalized = normalize_coefficients(coefficients)
    payload = {
        "schema": "imia.canonical-polynomial-coefficients.v1",
        "input_coefficients": list(coefficients),
        "normalized_coefficients": normalized,
        "canonical_semantics": "full coefficient function Nat -> Int of Polynomial Int",
        "zero_polynomial_encoding": [],
        "trailing_zero_policy": "remove all trailing zero coefficients",
        "formal_theorem": "IMIA.canonicalCoefficientFunction_eq_iff",
        "formal_status": "PENDING_LEAN_EXECUTION",
        "list_normalizer_formal_bridge": False,
        "millennium_solution": False,
    }
    return {"payload": payload, "sha256": digest(payload)}


def replay(artifact):
    try:
        p = artifact["payload"]
        return artifact == construct_canonical_artifact(p["input_coefficients"])
    except (KeyError, TypeError, ValueError):
        return False
