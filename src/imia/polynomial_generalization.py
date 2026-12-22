"""Generalize exact coefficient equality to polynomial evaluation.

The mathematical rule is substitution into a commutative ring. This module
checks coefficient certificates, not a formal proof of the substitution theorem.
No finite sample is used as a universal proof.
"""
from imia.identity_certificate import check
from imia.bounded_discovery import digest

RULE = "coefficient_equality_implies_evaluation_equality"


def construct_generalization(certificate):
    """Produce a replayable argument schema for all integers, not a Lean proof."""
    result = check(certificate)
    if result["status"] != "VERIFIED_IDENTITY":
        raise ValueError("verified coefficient equality required")
    p = certificate["payload"]
    payload = {
        "schema": "imia.polynomial-generalization.v1",
        "certificate_sha256": certificate["sha256"],
        "rule": RULE,
        "source_theory": "Z[x] coefficient representation",
        "target_theory": "integer polynomial evaluation",
        "domain": "all integers",
        "lhs": p["lhs"], "rhs": p["rhs"],
        "argument": [
            "For any integer x, evaluate each coefficient list as sum a_i*x^i.",
            "The checked certificate establishes equality of corresponding coefficients.",
            "Multiplication by x^i preserves equality for each index.",
            "Finite summation preserves equality, so the evaluations are equal for every integer x."
        ],
        "proof_status": "ARGUMENT_REQUIRES_FORMAL_REVIEW",
        "formal_proof_checked": False,
        "millennium_solution": False,
    }
    return {"payload": payload, "sha256": digest(payload)}


def replay(certificate, argument):
    """Reconstruct the exact argument; do not trust a supplied hash alone."""
    try:
        return argument == construct_generalization(certificate)
    except (ValueError, TypeError, KeyError):
        return False


def evaluate(coefficients, x):
    """Exact Horner evaluation over integers."""
    if type(x) is not int or any(type(a) is not int for a in coefficients):
        raise ValueError("integer coefficients and input required")
    value = 0
    for a in reversed(coefficients):
        value = value * x + a
    return value


def check_sample(certificate, x):
    """A concrete illustration, not evidence of universal validity."""
    p = certificate["payload"]
    a, b = evaluate(p["lhs"], x), evaluate(p["rhs"], x)
    return {"x": x, "lhs": a, "rhs": b, "equal": a == b,
            "scope": "single_integer", "universal_proof": False}


if __name__ == "__main__":
    import json
    from imia.identity_certificate import construct
    c = construct([1, 2, 1], [1, 2, 1])
    print(json.dumps(construct_generalization(c), indent=2, sort_keys=True))
