# Campaign 6 — P versus NP

Status: ARITHMETIC VP/VNP FORMALIZED; BOOLEAN P/NP TARGET OPEN

## Exact target

The standard question is whether every language with polynomial-time verifiable certificates is decidable in deterministic polynomial time: P =? NP. The target model and reductions must be frozen before formalization.

Official statement: https://www.claymath.org/millennium/p-vs-np/

## Relevant new algebraic-complexity claims

An OpenAI Math Release preprint dated 23 November 2026 claimed VP != VNP over every field, with a border arithmetic circuit lower bound and a Lean formalization. The repository history says the November 24 hierarchy and circuit-lower-bound manuscripts subsume the original result. A third-party mirror labels the original item withdrawn; the OpenAI repository says the original manuscript remains available unchanged. This publication-history discrepancy is recorded rather than resolved by assumption.

Sources:
- https://github.com/openai/math/blob/main/history.md
- https://github.com/openai/math/blob/main/preprints/VP-and-VNP-are-different-November-23-2026/README.md
- https://github.com/openai/math/blob/main/preprints/Paths-trees-and-grids-separate-Valiants-hierarchy-November-24-2026/paper.pdf
- https://github.com/openai/math/blob/main/lean/OAI/Computability/VPVNP/ClassSeparation.lean

VP != VNP is an algebraic circuit separation, not P != NP. It may contribute methods and lower-bound ideas, but no transfer to the Boolean/Turing-machine statement follows merely from analogy.

## Distinct routes

1. Boolean circuit lower bounds: prove superpolynomial lower bounds for explicit functions in models sufficient to separate P from NP.
2. Proof complexity: derive lower bounds for proof systems that would imply circuit or algorithmic lower bounds.
3. Communication complexity: use lifting theorems and query complexity, checking hypotheses and the exact target model.
4. Algebraic complexity: study VP/VNP, permanent/determinant, and border complexity; prove any required transfer separately.
5. Descriptive complexity: characterize P and NP via logics and finite structures; seek structural separations.
6. Barrier analysis: identify relativization, natural-proofs, and algebrization assumptions in every candidate and develop techniques that evade them.
7. Constructive/model-theoretic routes: investigate proof systems and computational models without conflating a formal theorem about one model with another.

## Proof obligations

- Pin the standard computational model, encoding, and polynomial reductions.
- Audit the exact VP/VNP theorem and field-characteristic restrictions independently.
- Determine whether any transfer theorem applies to Boolean P/NP; do not infer one.
- Test candidate lower bounds against relativization, natural-proofs, and algebrization barriers.
- Search for counterexamples to claimed model equivalences and hidden nonuniformity assumptions.
- Preserve failed approaches and exact restrictions.

No Boolean P-versus-NP separation is claimed by this cycle.


## Updated arithmetic-complexity result — 25 December 2026

**Disposition: VP ⊊ VNP FORMALIZED OVER EVERY FIELD; BOOLEAN P VERSUS NP REMAINS OPEN.**

The November 24 OpenAI Math family-379 formalization claims the strict arithmetic hierarchy
`VF(F) ⊊ VBP(F) ⊊ VP(F) ⊊ VNP(F)`
over every field. The exact VP/VNP result is recorded in `lean/OAI/Computability/VPVNP/Separation.lean`; the formalization scope in `lean/docs/379.md` carefully distinguishes exact circuit lower bounds from stronger quantitative border-complexity bounds in the manuscript that are not all formalized.

Sources:
- https://github.com/openai/math/blob/25d68c071b4859f800ddbe07a3d51f37830104d2/lean/OAI/Computability/VPVNP/Separation.lean
- https://github.com/openai/math/blob/25d68c071b4859f800ddbe07a3d51f37830104d2/lean/docs/379.md
- https://blog.computationalcomplexity.org/2026/

This is an important arithmetic-circuit separation, but it does not imply Boolean P ≠ NP. No transfer theorem is supplied by the inspected sources. The previous Cook–Levin equivalence remains valid and the Boolean target remains open. IMIA has not independently replayed this Lean development.
