# G7 — Universal-domain identity obligations

## Formal anchor

The Lean library already contains
`IMIA.integer_polynomial_semantic_equivalence` in
`formal/lean/IMIA/PolynomialEquivalence.lean`. It states that two integer
polynomials are equal exactly when their evaluations agree at every integer.
The aggregate `IMIA` library build compiles this theorem.

## Candidate-specific obligation

For a candidate pair (p,q : \\mathbb Z[X]), the theorem is useful only after
a proof establishes the universal premise:

[
\\forall x \\in \\mathbb Z,\\quad p(x)=q(x).
]

The new Python report binds that obligation to the exact domain, theorem name,
source digest, and candidate coefficient lists. Optional point evaluations
are retained as diagnostics. They are explicitly not a proof of the universal
premise.

## Acceptance boundary

- Lean compilation of the library checks the theorem artifact.
- Candidate-specific Lean replay must derive the universal evaluation premise.
- Only then may the extensionality theorem conclude polynomial equality.
- A report digest establishes integrity, not authenticity or mathematical truth.
- This milestone does not solve any Millennium Prize Problem.
