# Campaign 6 — P versus NP

Status: UNVERIFIED — BOOLEAN TARGET OPEN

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
