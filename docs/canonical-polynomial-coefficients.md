# Canonical polynomial coefficients and finite-list bridge

## Semantic canonical form

A polynomial over `Int` is uniquely determined by its complete coefficient
function `Nat -> Int`. The Lean module `IMIA/CanonicalCoefficients.lean`
formalizes coefficient extensionality, injectivity, and finite support:

```
canonicalCoefficientFunction p = canonicalCoefficientFunction q ↔ p = q
```

## Finite-list interpretation

A finite coefficient list is interpreted in ascending order, with the constant
term first, by `imiaListPolynomial`. Its Horner evaluation is proved equal to
the corresponding polynomial evaluation. The new
`IMIA/FiniteListPolynomialBridge.lean` module establishes:

- Equality of the complete coefficient functions of two interpreted lists iff
  their Lean polynomial objects are equal.
- Equality of their evaluations at **every integer** iff their polynomial
  objects are equal.

These are universal semantic theorems, not finite-sample checks.

## Canonical serialization boundary

The Python normalizer removes trailing zeros and represents zero by the empty
list. Thus `[1, 2]` and `[1, 2, 0, 0]` produce the same canonical artifact.
The Lean bridge proves semantic equivalence through polynomial objects and
coefficient functions. It does **not** yet prove a standalone theorem that
equality of normalized Python lists is equivalent to polynomial equality;
that exact serialization-extensionality theorem remains a separate obligation.

Run:

```sh
cd formal/lean
lake update
lake env lean IMIA/CanonicalCoefficients.lean
lake env lean IMIA/PolynomialEquivalence.lean
lake env lean IMIA/FiniteListPolynomialBridge.lean
```

No theorem here constitutes a Millennium Prize Problem solution.
