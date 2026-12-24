"""Differential checks against SymPy, an external exact-algebra implementation."""
from __future__ import annotations

import random
from fractions import Fraction

import pytest

sp = pytest.importorskip("sympy", reason="optional SymPy differential-reference dependency")

from imia.symbolic_polynomial import (
    add_polynomials,
    differentiate_polynomial,
    evaluate_polynomial,
    multiply_polynomials,
    normalize_polynomial,
)

_SYMBOLS = {name: sp.Symbol(name) for name in ("x", "y", "z")}
_GENERATORS = tuple(_SYMBOLS[name] for name in ("x", "y", "z"))


def _sympy_expr(terms):
    expression = sp.Integer(0)
    for term in terms:
        raw = term["coefficient"]
        coefficient = (
            sp.Rational(raw["numerator"], raw["denominator"])
            if isinstance(raw, dict)
            else sp.Rational(raw)
        )
        monomial = sp.Integer(1)
        for name, exponent in term.get("powers", {}).items():
            monomial *= _SYMBOLS[name] ** exponent
        expression += coefficient * monomial
    return expression


def _assert_equal_polynomials(actual, expected):
    actual_poly = sp.Poly(_sympy_expr(actual), *_GENERATORS, domain=sp.QQ)
    expected_poly = sp.Poly(expected, *_GENERATORS, domain=sp.QQ)
    assert actual_poly == expected_poly


def _random_polynomial(rng):
    terms = []
    for _ in range(rng.randint(0, 7)):
        coefficient = Fraction(rng.randint(-7, 7), rng.randint(1, 7))
        terms.append({
            "coefficient": {
                "numerator": coefficient.numerator,
                "denominator": coefficient.denominator,
            },
            "powers": {
                name: exponent
                for name in _SYMBOLS
                if (exponent := rng.randint(0, 4)) > 0
            },
        })
    return terms


def test_exact_polynomial_operations_match_sympy_on_seeded_fixtures():
    rng = random.Random(20261224)
    for _ in range(120):
        left = _random_polynomial(rng)
        right = _random_polynomial(rng)
        left_ref = _sympy_expr(left)
        right_ref = _sympy_expr(right)

        _assert_equal_polynomials(normalize_polynomial(left), left_ref)
        _assert_equal_polynomials(add_polynomials(left, right), left_ref + right_ref)
        _assert_equal_polynomials(
            multiply_polynomials(left, right), left_ref * right_ref
        )
        variable = rng.choice(tuple(_SYMBOLS))
        _assert_equal_polynomials(
            differentiate_polynomial(left, variable),
            sp.diff(left_ref, _SYMBOLS[variable]),
        )

        assignment = {
            name: Fraction(rng.randint(-5, 5), rng.randint(1, 5))
            for name in _SYMBOLS
        }
        production_value = evaluate_polynomial(left, assignment)
        substitutions = {
            _SYMBOLS[name]: sp.Rational(value.numerator, value.denominator)
            for name, value in assignment.items()
        }
        reference_value = left_ref.subs(substitutions)
        assert sp.Rational(
            production_value.numerator, production_value.denominator
        ) == reference_value


def test_zero_cancellation_and_rational_coefficients_match_sympy():
    left = [
        {"coefficient": {"numerator": 2, "denominator": 3}, "powers": {"x": 2}},
        {"coefficient": {"numerator": -2, "denominator": 3}, "powers": {"x": 2}},
        {"coefficient": {"numerator": 5, "denominator": 7}, "powers": {"y": 1}},
    ]
    right = [
        {"coefficient": {"numerator": -5, "denominator": 7}, "powers": {"y": 1}},
        {"coefficient": 3, "powers": {}},
    ]
    _assert_equal_polynomials(normalize_polynomial(left), _sympy_expr(left))
    _assert_equal_polynomials(add_polynomials(left, right), _sympy_expr(left) + _sympy_expr(right))
    _assert_equal_polynomials(multiply_polynomials(left, right), _sympy_expr(left) * _sympy_expr(right))
