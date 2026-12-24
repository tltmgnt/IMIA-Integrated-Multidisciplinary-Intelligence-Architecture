"""Differential tests against a separately implemented sparse-Q oracle."""
from __future__ import annotations
import random
from fractions import Fraction
from imia.symbolic_polynomial import add_polynomials, differentiate_polynomial, evaluate_polynomial, multiply_polynomials, normalize_polynomial

VARIABLES = ("x", "y", "z")

def oracle_decode(terms):
    result = {}
    for term in terms:
        monomial = tuple(sorted((n, e) for n, e in term.get("powers", {}).items() if e))
        c = term["coefficient"]
        c = Fraction(c["numerator"], c["denominator"]) if isinstance(c, dict) else Fraction(c)
        result[monomial] = result.get(monomial, Fraction(0)) + c
    return {m: c for m, c in result.items() if c}

def oracle_encode(poly):
    return [{"coefficient": {"numerator": c.numerator, "denominator": c.denominator},
             "powers": dict(m)} for m, c in sorted(poly.items(), key=lambda item: item[0], reverse=True) if c]

def oracle_add(a, b):
    out = dict(a)
    for m, c in b.items():
        out[m] = out.get(m, Fraction(0)) + c
    return {m: c for m, c in out.items() if c}

def oracle_multiply(a, b):
    out = {}
    for lm, lc in a.items():
        for rm, rc in b.items():
            powers = dict(lm)
            for name, exponent in rm:
                powers[name] = powers.get(name, 0) + exponent
            monomial = tuple(sorted(powers.items()))
            out[monomial] = out.get(monomial, Fraction(0)) + lc * rc
    return {m: c for m, c in out.items() if c}

def oracle_derivative(poly, variable):
    out = {}
    for monomial, coefficient in poly.items():
        powers = dict(monomial)
        exponent = powers.get(variable, 0)
        if exponent:
            powers[variable] = exponent - 1
            reduced = tuple(sorted((n, e) for n, e in powers.items() if e))
            out[reduced] = out.get(reduced, Fraction(0)) + coefficient * exponent
    return {m: c for m, c in out.items() if c}

def oracle_evaluate(poly, assignment):
    total = Fraction(0)
    for monomial, coefficient in poly.items():
        value = coefficient
        for name, exponent in monomial:
            value *= assignment[name] ** exponent
        total += value
    return total

def random_polynomial(rng):
    terms = []
    for _ in range(rng.randint(0, 12)):
        powers = {n: rng.randint(0, 3) for n in VARIABLES}
        terms.append({"coefficient": {"numerator": rng.randint(-5, 5), "denominator": rng.randint(1, 5)},
                      "powers": {n: e for n, e in powers.items() if e}})
    return terms

def test_seeded_randomized_operations_match_independent_sparse_oracle():
    rng = random.Random(20261224)
    for _case in range(160):
        left, right = random_polynomial(rng), random_polynomial(rng)
        left_ref, right_ref = oracle_decode(left), oracle_decode(right)
        assert normalize_polynomial(left) == oracle_encode(left_ref)
        assert add_polynomials(left, right) == oracle_encode(oracle_add(left_ref, right_ref))
        assert multiply_polynomials(left, right) == oracle_encode(oracle_multiply(left_ref, right_ref))
        variable = rng.choice(VARIABLES)
        assert differentiate_polynomial(left, variable) == oracle_encode(oracle_derivative(left_ref, variable))
        assignment = {n: Fraction(rng.randint(-3, 3), rng.randint(1, 4)) for n in VARIABLES}
        assert evaluate_polynomial(left, assignment) == oracle_evaluate(left_ref, assignment)

def test_seeded_oracle_replay_is_deterministic():
    def replay(seed):
        rng = random.Random(seed)
        return [(normalize_polynomial(a), add_polynomials(a, b), multiply_polynomials(a, b))
                for a, b in ((random_polynomial(rng), random_polynomial(rng)) for _ in range(20))]
    assert replay(41) == replay(41)
    assert replay(41) != replay(42)
