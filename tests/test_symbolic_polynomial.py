from fractions import Fraction

import pytest

from imia.symbolic_polynomial import (
    SymbolicPolynomialError,
    add_polynomials,
    differentiate_polynomial,
    equivalent_polynomials,
    evaluate_polynomial,
    multiply_polynomials,
    normalize_polynomial,
)


def test_normalization_combines_terms_and_reduces_rationals():
    result = normalize_polynomial([
        {"coefficient": {"numerator": 1, "denominator": 2}, "powers": {"x": 2}},
        {"coefficient": {"numerator": 1, "denominator": 3}, "powers": {"x": 2}},
        {"coefficient": -1, "powers": {"x": 2}},
        {"coefficient": 7, "powers": {}},
    ])
    assert result == [
        {"coefficient": {"numerator": -1, "denominator": 6}, "powers": {"x": 2}},
        {"coefficient": {"numerator": 7, "denominator": 1}, "powers": {}},
    ]


def test_addition_and_multiplication_are_exact():
    x = [{"coefficient": 1, "powers": {"x": 1}}]
    one = [{"coefficient": 1, "powers": {}}]
    assert add_polynomials(x, one) == normalize_polynomial(x + one)
    assert multiply_polynomials(x, one) == normalize_polynomial(x)


def test_rational_coefficients_survive_products_and_derivatives():
    half_x = [{"coefficient": {"numerator": 1, "denominator": 2}, "powers": {"x": 1}}]
    product = multiply_polynomials(half_x, half_x)
    assert product == [{
        "coefficient": {"numerator": 1, "denominator": 4},
        "powers": {"x": 2},
    }]
    derivative = differentiate_polynomial(product, "x")
    assert derivative == [{
        "coefficient": {"numerator": 1, "denominator": 2},
        "powers": {"x": 1},
    }]


def test_multiplication_expands_and_collects_like_terms():
    x_plus_one = [
        {"coefficient": 1, "powers": {"x": 1}},
        {"coefficient": 1, "powers": {}},
    ]
    square = multiply_polynomials(x_plus_one, x_plus_one)
    assert square == normalize_polynomial([
        {"coefficient": 1, "powers": {"x": 2}},
        {"coefficient": 2, "powers": {"x": 1}},
        {"coefficient": 1, "powers": {}},
    ])


def test_exact_rational_differentiation():
    polynomial = [
        {"coefficient": {"numerator": 1, "denominator": 2}, "powers": {"x": 3, "y": 1}},
        {"coefficient": 4, "powers": {"y": 2}},
    ]
    derivative = differentiate_polynomial(polynomial, "x")
    assert derivative == [{
        "coefficient": {"numerator": 3, "denominator": 2},
        "powers": {"x": 2, "y": 1},
    }]


def test_exact_rational_evaluation():
    polynomial = [
        {"coefficient": {"numerator": 1, "denominator": 2}, "powers": {"x": 2}},
        {"coefficient": 1, "powers": {}},
    ]
    assert evaluate_polynomial(polynomial, {"x": {"numerator": 2, "denominator": 3}}) == Fraction(11, 9)


def test_equivalence_uses_canonical_form():
    left = [{"coefficient": 2, "powers": {"x": 1}}, {"coefficient": 1, "powers": {"x": 1}}]
    right = [{"coefficient": 3, "powers": {"x": 1}}]
    assert equivalent_polynomials(left, right)


@pytest.mark.parametrize("bad", [
    [{"coefficient": True, "powers": {}}],
    [{"coefficient": 1.25, "powers": {}}],
    [{"coefficient": {"numerator": 1, "denominator": 0}, "powers": {}}],
    [{"coefficient": 1, "powers": {"x": -1}}],
    [{"coefficient": 1, "powers": {"": 2}}],
])
def test_malformed_inputs_fail_closed(bad):
    with pytest.raises(SymbolicPolynomialError):
        normalize_polynomial(bad)


def test_missing_evaluation_variable_fails_closed():
    with pytest.raises(SymbolicPolynomialError, match="missing value"):
        evaluate_polynomial([{"coefficient": 1, "powers": {"x": 1}}], {})
