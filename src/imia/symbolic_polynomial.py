"""Exact rational multivariate polynomial normalization and calculus primitives.

This module manipulates finite polynomials over Q. It does not simplify general
rational functions, solve equations, or prove identities beyond exact equality
of the normalized polynomial representation.
"""
from __future__ import annotations

from fractions import Fraction
from typing import Any


class SymbolicPolynomialError(ValueError):
    """Raised for malformed or unsupported exact polynomial expressions."""


def _fraction(value: Any) -> Fraction:
    if isinstance(value, Fraction):
        return value
    if type(value) is int:
        return Fraction(value)
    if isinstance(value, dict) and set(value) == {"numerator", "denominator"}:
        numerator, denominator = value["numerator"], value["denominator"]
        if type(numerator) is not int or type(denominator) is not int or denominator == 0:
            raise SymbolicPolynomialError("rational coefficient requires integer numerator and nonzero denominator")
        return Fraction(numerator, denominator)
    raise SymbolicPolynomialError("coefficient must be an integer or numerator/denominator object")


def _powers(raw: Any) -> tuple[tuple[str, int], ...]:
    if not isinstance(raw, dict):
        raise SymbolicPolynomialError("powers must be an object")
    result = []
    for name, exponent in raw.items():
        if not isinstance(name, str) or not name:
            raise SymbolicPolynomialError("variable names must be non-empty strings")
        if type(exponent) is not int or exponent < 0:
            raise SymbolicPolynomialError("exponents must be non-negative integers")
        if exponent:
            result.append((name, exponent))
    return tuple(sorted(result))


def _encode(coefficient: Fraction, powers: tuple[tuple[str, int], ...]) -> dict[str, Any]:
    return {
        "coefficient": {
            "numerator": coefficient.numerator,
            "denominator": coefficient.denominator,
        },
        "powers": dict(powers),
    }


def normalize_polynomial(terms: Any) -> list[dict[str, Any]]:
    """Combine like terms, reduce rational coefficients, and sort canonically."""
    if not isinstance(terms, list):
        raise SymbolicPolynomialError("polynomial must be a list of terms")
    combined: dict[tuple[tuple[str, int], ...], Fraction] = {}
    for index, term in enumerate(terms):
        if not isinstance(term, dict) or set(term) - {"coefficient", "powers"}:
            raise SymbolicPolynomialError(f"term {index} must contain only coefficient and powers")
        if "coefficient" not in term:
            raise SymbolicPolynomialError(f"term {index} is missing coefficient")
        coefficient = _fraction(term["coefficient"])
        powers = _powers(term.get("powers", {}))
        combined[powers] = combined.get(powers, Fraction(0)) + coefficient
    ordered = sorted(
        ((powers, coefficient) for powers, coefficient in combined.items() if coefficient),
        key=lambda item: item[0],
        reverse=True,
    )
    return [_encode(coefficient, powers) for powers, coefficient in ordered]


def add_polynomials(left: Any, right: Any) -> list[dict[str, Any]]:
    """Return the exact normalized sum of two rational polynomials."""
    return normalize_polynomial(normalize_polynomial(left) + normalize_polynomial(right))


def multiply_polynomials(left: Any, right: Any) -> list[dict[str, Any]]:
    """Return the exact normalized product of two rational polynomials."""
    a, b = normalize_polynomial(left), normalize_polynomial(right)
    products = []
    for first in a:
        for second in b:
            powers: dict[str, int] = dict(first["powers"])
            for name, exponent in second["powers"].items():
                powers[name] = powers.get(name, 0) + exponent
            c1 = _fraction(first["coefficient"])
            c2 = _fraction(second["coefficient"])
            products.append({"coefficient": c1 * c2, "powers": powers})
    return normalize_polynomial(products)


def differentiate_polynomial(terms: Any, variable: str) -> list[dict[str, Any]]:
    """Differentiate exactly with respect to one named variable."""
    if not isinstance(variable, str) or not variable:
        raise SymbolicPolynomialError("variable must be a non-empty string")
    result = []
    for term in normalize_polynomial(terms):
        powers = dict(term["powers"])
        exponent = powers.get(variable, 0)
        if exponent == 0:
            continue
        powers[variable] = exponent - 1
        result.append({
            "coefficient": _fraction(term["coefficient"]) * exponent,
            "powers": powers,
        })
    return normalize_polynomial(result)


def evaluate_polynomial(terms: Any, assignment: dict[str, Any]) -> Fraction:
    """Evaluate exactly at rational values supplied for every occurring variable."""
    if not isinstance(assignment, dict):
        raise SymbolicPolynomialError("assignment must be an object")
    total = Fraction(0)
    for term in normalize_polynomial(terms):
        value = _fraction(term["coefficient"])
        for name, exponent in term["powers"].items():
            if name not in assignment:
                raise SymbolicPolynomialError(f"missing value for variable {name}")
            value *= _fraction(assignment[name]) ** exponent
        total += value
    return total


def equivalent_polynomials(left: Any, right: Any) -> bool:
    """Return whether two inputs denote the same polynomial over Q."""
    return normalize_polynomial(left) == normalize_polynomial(right)
