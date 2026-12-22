# Canonical polynomial coefficients

## Semantic canonical form

A polynomial over `Int` is uniquely determined by its complete coefficient
function `Nat -> Int`. The Lean module
`IMIA/CanonicalCoefficients.lean` formalizes coefficient extensionality,
injectivity of the coefficient-function representation, and finite support.

The formal equivalence is:

```
canonicalCoefficientFunction p = canonicalCoefficientFunction q ↔ p = q
```

## Finite-list serialization

A finite ascending coefficient list is normalized by removing every trailing
zero. The zero polynomial is represented by the empty list. This prevents
multiple finite-list encodings such as `[1, 2]` and `[1, 2, 0, 0]` from
being treated as different canonical serializations.

The Python artifact generator and tests enforce this normalization and replay
integrity. The Lean theorem currently proves uniqueness of the complete
coefficient-function representation; it does **not yet** prove that equality
of the normalized Python lists is equivalent to equality of their Lean
polynomial interpretations. That list-normalizer bridge is a remaining
formal obligation.

Run:

```sh
cd formal/lean
lake env lean IMIA/CanonicalCoefficients.lean
```

A successful Lean run checks the stated coefficient-function theorem only.
It is not evidence for any Millennium Prize Problem solution.
