# G8 — Semantic translation: coefficient lists to Lean polynomials

## Translation

The source representation is a finite list of integer coefficients in
ascending order (constant term first). The target representation is
`Polynomial Int` in Lean.

The formal library provides two relevant results:

- `IMIA.eval_imiaListPolynomial`: evaluation of the translated polynomial
  equals Horner evaluation of the source list for every integer input.
- `IMIA.finiteList_integer_semantics_iff`: two source lists have equal
  interpreted polynomial objects exactly when their Horner semantics agree
  for every integer.

Together these specify a semantics-preserving translation and a universal
reflection criterion. Neither result allows finite sample agreement to stand
in for universal equality.

## Evidence artifact

`imia.g8_semantic_translation` records the source identity and digest,
normalized coefficient list, target representation, Lean theorem references,
and explicit proof-status boundaries. Its digest detects accidental or
adversarial mutation of the record; it does not authenticate the source or
execute Lean.

## Acceptance boundary

- The aggregate Lean library build checks the referenced formal theorems.
- A candidate-specific equivalence still requires proving the universal
  evaluation premise and replaying the Lean derivation.
- Python normalization is not claimed as a standalone Lean theorem.
- No Millennium Prize Problem is claimed solved.
