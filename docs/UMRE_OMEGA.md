# UMRE-Ω — Mathematical Reasoning Expansion

## Purpose

UMRE-Ω expands IMIA beyond its original linear bounded-integer vertical slice
through an explicit family of mathematical backends. This increment supplies
an exact reference backend for integer-coefficient polynomial optimization and
finite-domain conjecture counterexample search.

## Implemented in this increment

- Integer-coefficient multivariate polynomials represented as sums of terms.
- Nonlinear monomials of arbitrary finite degree.
- Finite bounded integer variable domains.
- Polynomial equality and inequality constraints.
- Polynomial min/max objectives.
- Exact integer evaluation without floating-point rounding.
- Exhaustive search with a declared state budget.
- Independent full-domain re-enumeration of the selected optimum.
- Finite-box counterexample search for universal polynomial claims.
- Explicit proof status and fail-closed resource handling.

### Polynomial JSON representation

A polynomial is a non-empty list of terms. Each term contains an integer
`coefficient` and a `powers` map from variable name to non-negative integer
exponent. The empty powers map denotes a constant.

```json
[
  {"coefficient": 2, "powers": {"x": 2}},
  {"coefficient": -3, "powers": {"x": 1, "y": 1}},
  {"coefficient": 5, "powers": {}}
]
```

This represents 2x² - 3xy + 5.

## API

```python
from imia.polynomial import solve_polynomial_problem, search_polynomial_conjecture

result = solve_polynomial_problem(problem, max_states=100_000)
search = search_polynomial_conjecture(
    {
        "variables": {"n": {"min": -100, "max": 100}},
        "claim": {
            "terms": [{"coefficient": 1, "powers": {"n": 2}}],
            "sense": ">=",
            "rhs": 0,
        },
    },
    max_states=100_000,
)
```

## Assurance semantics

A solver result is exact only for the encoded integer polynomial and the
complete finite integer box. The optimum or infeasibility statement does not
extend beyond that box. The independent verification pass re-enumerates the
same declared mathematical model using a separate pass through the domain; it
is not an independent implementation or independent human review.

A counterexample found in the declared box refutes the encoded universal claim
over any broader domain containing that point, provided the encoding and
assumptions are correct. No counterexample in the box is not a proof outside
the box and does not promote a conjecture. All finite conjecture searches
return `proof_status=NOT_PROVED` and
`claim_promotion_authorized=false`.

## Explicit remaining boundaries

This backend does not support continuous variables, real algebraic decision
procedures, transcendental functions, arbitrary nonlinear programming,
unbounded optimization, symbolic quantifier elimination, general theorem
proving, or unrestricted conjecture decision. General Diophantine solvability
is undecidable; no universal solver can decide all such inputs.

## Next solver-family gates

1. Add independent CAS comparison fixtures and randomized differential tests for the exact rational symbolic polynomial backend. The initial normalization, arithmetic, differentiation, and evaluation kernel is implemented in docs/UMRE_RATIONAL_SYMBOLIC.md.
2. Add SMT/SAT adapters for supported theories, preserving solver versions,
   options, proof/certificate availability, and independent checking.
3. Add interval arithmetic and validated numerical methods for continuous
   nonlinear systems; distinguish approximate roots from certified enclosures.
4. Add continuous nonlinear optimization backends with explicit local/global
   guarantee classes and independently checkable certificates where available.
5. Expand conjecture research with formal statement parsing, theorem libraries,
   proof-obligation graphs, counterexample search, and Lean proof artifacts.
6. Never interpret bounded testing, numerical convergence, or a solver's
   "success" label as a general mathematical proof.

## Acceptance criteria

- Exact results on finite integer polynomial fixtures.
- Negative tests for malformed terms, unknown variables, negative exponents,
  booleans masquerading as integers, and non-finite/oversized inputs.
- Budget exhaustion must fail closed.
- Candidate and optimum must be independently re-enumerated.
- Counterexamples must include a concrete assignment.
- Absence of counterexamples must remain explicitly non-proving.
- Full repository lint, tests, and CI must pass before merge.


## Exact rational symbolic polynomial layer

The additive `imia.symbolic_polynomial` module provides canonical normalization
of multivariate polynomials over Q, exact addition and multiplication,
symbolic differentiation, exact rational evaluation, and polynomial equality
by canonical form. Integer and rational coefficients are accepted; floating
point values and malformed exponents fail closed. This is not general-purpose
symbolic algebra and does not include rational functions, equation solving,
Gröbner bases, or independent CAS/Lean verification.
