"""Degree-bounded finite-evaluation identity certificates.

The Lean theorem supplies the mathematical implication. This Python layer
checks concrete coefficient lists, distinct sample points, evaluations, and
the strict sample-count/degree condition before emitting a replayable record.
"""
from imia.bounded_discovery import digest
from imia.canonical_polynomial_coefficients import normalize_coefficients


def _eval(coefficients, x):
    total = 0
    for coefficient in reversed(coefficients):
        total = total * x + coefficient
    return total


def _degree_bound(coefficients):
    # Conservative natural-degree bound; zero is assigned bound zero.
    return max(len(coefficients) - 1, 0)


def construct_finite_degree_identity_certificate(
    left_coefficients, right_coefficients, sample_points
):
    left = normalize_coefficients(left_coefficients)
    right = normalize_coefficients(right_coefficients)
    points = list(sample_points)
    if len(set(points)) != len(points):
        raise ValueError("sample points must be pairwise distinct")
    degree_bound = max(_degree_bound(left), _degree_bound(right))
    if len(points) <= degree_bound:
        raise ValueError("need strictly more distinct points than the degree bound")
    left_values = [_eval(left, x) for x in points]
    right_values = [_eval(right, x) for x in points]
    if left_values != right_values:
        raise ValueError("polynomials disagree at one or more supplied points")
    payload = {
        "schema": "imia.g7.finite-degree-polynomial-identity.v1",
        "left_coefficients": left,
        "right_coefficients": right,
        "coefficient_order": "ascending; constant term first",
        "sample_points": points,
        "left_evaluations": left_values,
        "right_evaluations": right_values,
        "distinct_points": True,
        "degree_bound": degree_bound,
        "sample_count": len(points),
        "strict_degree_cardinality": True,
        "lean_module": "IMIA.FiniteDegreeIdentity",
        "lean_theorem": "IMIA.polynomial_eq_of_finite_eval_with_degree_bound",
        "finite_samples_alone_are_proof": False,
        "millennium_solution": False,
    }
    return {"payload": payload, "sha256": digest(payload)}


def replay_finite_degree_identity_certificate(artifact):
    try:
        p = artifact["payload"]
        expected = construct_finite_degree_identity_certificate(
            p["left_coefficients"], p["right_coefficients"], p["sample_points"]
        )
        return artifact == expected
    except (KeyError, TypeError, ValueError):
        return False
