"""Replayable bridge artifacts for normalized finite polynomial lists.

The Lean theorem establishes equivalence between universal integer evaluation,
the interpreted Polynomial Int object, and its complete coefficient function.
Finite-list normalization is deterministic serialization; it is not itself
presented as a Lean-proved list-extensionality theorem.
"""
from imia.bounded_discovery import digest
from imia.canonical_polynomial_coefficients import normalize_coefficients


def construct_bridge_artifact(coefficients):
    normalized = normalize_coefficients(coefficients)
    payload = {
        "schema": "imia.finite-list-polynomial-semantic-bridge.v1",
        "coefficient_order": "ascending; constant term first",
        "normalized_coefficients": normalized,
        "zero_encoding": [],
        "lean_module": "IMIA.FiniteListPolynomialBridge",
        "lean_theorems": [
            "IMIA.finiteList_coefficient_function_eq_iff",
            "IMIA.finiteList_integer_semantics_iff",
        ],
        "universal_domain": "all integers",
        "finite_sample_is_proof": False,
        "normalized_list_extensionality_proved": False,
        "millennium_solution": False,
    }
    return {"payload": payload, "sha256": digest(payload)}


def replay(artifact):
    try:
        p = artifact["payload"]
        expected = construct_bridge_artifact(p["normalized_coefficients"])
        return artifact == expected
    except (KeyError, TypeError, ValueError):
        return False
