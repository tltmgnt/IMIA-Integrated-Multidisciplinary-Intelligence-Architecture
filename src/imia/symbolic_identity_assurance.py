"""Claim-scoped assurance for exact polynomial identities over the rationals.

The adapter compares canonical sparse-Q inputs with SymPy's polynomial domain.
It records independent computational evidence but never treats that evidence as
human mathematical review or a formal proof artifact.
"""
from __future__ import annotations

from hashlib import sha256
import json
from typing import Any

from imia.mathematical_assurance import assess_mathematical_claim
from imia.symbolic_polynomial import normalize_polynomial


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def _digest(value: Any) -> str:
    return sha256(_canonical(value).encode("utf-8")).hexdigest()


def _sympy_expression(terms: list[dict[str, Any]], symbols: dict[str, Any], sympy: Any) -> Any:
    expression = sympy.Integer(0)
    for term in terms:
        raw = term["coefficient"]
        coefficient = (
            sympy.Rational(raw["numerator"], raw["denominator"])
            if isinstance(raw, dict)
            else sympy.Rational(raw)
        )
        monomial = sympy.Integer(1)
        for name, exponent in term["powers"].items():
            monomial *= symbols[name] ** exponent
        expression += coefficient * monomial
    return expression


def assess_symbolic_polynomial_identity(
    left: Any, right: Any, *, variables: list[str] | None = None
) -> dict[str, Any]:
    """Compare two sparse rational polynomials and attach a fail-closed dossier.

    The identity is interpreted in Q[x_1, ..., x_n]. Inputs are finite
    polynomials, so there are no denominator-induced singularities. SymPy is
    used as a separately implemented exact-algebra reference. A successful
    comparison is still not a substitute for independent human review.
    """
    left_normalized = normalize_polynomial(left)
    right_normalized = normalize_polynomial(right)
    occurring = {
        name
        for term in left_normalized + right_normalized
        for name in term["powers"]
    }
    if variables is None:
        variable_names = sorted(occurring)
    else:
        if not isinstance(variables, list) or any(
            not isinstance(name, str) or not name for name in variables
        ):
            raise ValueError("variables must be a list of non-empty strings")
        if len(set(variables)) != len(variables):
            raise ValueError("variables must not contain duplicates")
        if not occurring.issubset(set(variables)):
            raise ValueError("variables must include every variable occurring in either polynomial")
        variable_names = sorted(variables)

    try:
        import sympy as sp
    except ImportError as exc:  # pragma: no cover - exercised in minimal installs
        raise RuntimeError(
            "SymPy is required for an independent symbolic identity comparison; "
            "install the sympy-test extra"
        ) from exc

    symbols = {name: sp.Symbol(name) for name in variable_names}
    left_expr = _sympy_expression(left_normalized, symbols, sp)
    right_expr = _sympy_expression(right_normalized, symbols, sp)
    generators = tuple(symbols[name] for name in variable_names)
    if generators:
        left_poly = sp.Poly(left_expr, *generators, domain=sp.QQ)
        right_poly = sp.Poly(right_expr, *generators, domain=sp.QQ)
    else:
        left_poly = sp.Poly(left_expr, domain=sp.QQ)
        right_poly = sp.Poly(right_expr, domain=sp.QQ)

    identity_holds = left_poly == right_poly
    evidence_payload = {
        "left": left_normalized,
        "right": right_normalized,
        "variables": variable_names,
        "coefficient_field": "Q",
        "sympy_version": sp.__version__,
        "identity_holds": identity_holds,
    }
    reference_digest = _digest(evidence_payload)
    artifact_digest = _digest({
        "input": {"left": left_normalized, "right": right_normalized,
                  "variables": variable_names},
        "reference": evidence_payload,
    })
    expression_text = _canonical({
        "left": left_normalized,
        "right": right_normalized,
        "relation": "equals",
    })
    dossier = {
        "schema": "imia.mathematical-claim/1.0",
        "claim_id": f"symbolic-polynomial-identity:{artifact_digest}",
        "claim_type": "SYMBOLIC_IDENTITY",
        "statement": "The left and right expressions are identical in Q[variables].",
        "domain": f"Polynomial ring Q[{', '.join(variable_names)}]" if variable_names else "Q",
        "assumptions": [
            "Both inputs are finite sparse polynomials with rational coefficients.",
            "Variables are algebraically independent indeterminates over Q.",
            "The encoded terms faithfully represent the intended expressions.",
        ],
        "derivation": {
            "method": "exact sparse-Q normalization followed by SymPy Poly equality over QQ",
            "artifact_sha256": artifact_digest,
        },
        "proof_obligations": [{
            "id": "POLYNOMIAL_DIFFERENCE_ZERO",
            "description": "The exact polynomial difference must be the zero polynomial over Q.",
            "status": "DISCHARGED" if identity_holds else "OPEN",
        }],
        "counterexample_search": {
            "method": "exact coefficient comparison in the polynomial ring; no sampling",
            "scope": f"All assignments in Q^{len(variable_names)}" if variable_names else "The constant field Q",
            "status": (
                "NO_COUNTEREXAMPLE_FOUND_WITHIN_SCOPE"
                if identity_holds else "NOT_PERFORMED"
            ),
        },
        "independent_check": {
            "method": f"SymPy {sp.__version__} exact Poly equality over QQ",
            "status": "PASSED" if identity_holds else "FAILED",
            **({"artifact_sha256": reference_digest} if identity_holds else {}),
        },
        "validation": {
            "software_tests": "NOT_PERFORMED",
            "mathematical_review": "NOT_PERFORMED",
            "formal_proof": "NOT_APPLICABLE",
        },
        "provenance": [{
            "kind": "input_and_reference_fingerprint",
            "reference": artifact_digest,
        }, {
            "kind": "independent_cas",
            "reference": f"SymPy {sp.__version__}; evidence SHA-256 {reference_digest}",
        }],
        "limitations": [
            "This adapter covers polynomial identities over Q only, not general rational functions.",
            "It does not establish identities over rings or fields other than Q.",
            "A SymPy differential check is computational corroboration, not formal proof.",
            "Human mathematical review and any required formal proof remain separate obligations.",
            "The adapter does not mutate TECT state or assert scientific truth.",
        ],
        "class_evidence": {
            "exact_expression": expression_text,
            "domain_checks": [
                "All coefficients are exact rational numbers in Q.",
                "All exponents are non-negative integers.",
                f"Every occurring variable is included in the declared variable set: {variable_names}.",
            ],
            "singularity_checks": (
                "Not applicable: polynomial expressions have no denominator or pole singularities."
            ),
            "independent_cas_or_hand_derivation": (
                f"SymPy {sp.__version__} compared exact Poly objects over QQ; "
                f"reference evidence SHA-256={reference_digest}."
            ),
        },
    }
    assessment = assess_mathematical_claim(dossier)
    return {
        "schema": "imia.symbolic-identity-assessment/1.0",
        "identity_holds": identity_holds,
        "left_normalized": left_normalized,
        "right_normalized": right_normalized,
        "independent_reference": {
            "name": "SymPy",
            "version": sp.__version__,
            "method": "Poly equality over QQ",
            "evidence_sha256": reference_digest,
        },
        "mathematical_assurance": assessment,
        "claim_dossier": dossier,
        "limitations": dossier["limitations"],
    }
