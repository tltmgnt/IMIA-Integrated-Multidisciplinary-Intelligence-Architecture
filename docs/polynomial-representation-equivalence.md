# Polynomial representation equivalence (G8)

This milestone formalizes the semantic equivalence between a polynomial object
in `Polynomial Int` and its integer evaluation function.

## Formal statements

The Lean module `formal/lean/IMIA/PolynomialEquivalence.lean` defines a
Horner interpretation of finite coefficient lists and proves:

1. The list evaluator agrees with evaluation of the corresponding
   `Polynomial Int` object.
2. If two integer polynomials agree at every integer input, they are equal
   as polynomial objects (`Polynomial.funext` over the infinite integral
   domain `Int`).
3. Polynomial object equality is equivalent to pointwise equality of their
   integer evaluations.

This supplies both preservation and reflection at the level of polynomial
objects, rather than relying on finite sample checks.

## Important representation boundary

Arbitrary finite coefficient lists are not unique syntax for polynomials:
adding trailing zero coefficients does not change the represented polynomial.
Therefore this milestone does **not** claim that pointwise equality implies
literal list equality. A later canonical-form milestone must define and prove
uniqueness of normalized coefficient lists (including the zero polynomial).

## Verification

Run from `formal/lean`:

```sh
lake env lean IMIA/PolynomialEquivalence.lean
```

Python artifact tests:

```sh
PYTHONPATH=src python -m unittest tests/test_polynomial_representation_equivalence.py
```

Exported artifacts remain pending until the pinned Lean toolchain executes
successfully. A CI pass verifies this scoped theorem only; it does not solve a
Millennium Prize Problem or establish arbitrary equivalence between theories.
