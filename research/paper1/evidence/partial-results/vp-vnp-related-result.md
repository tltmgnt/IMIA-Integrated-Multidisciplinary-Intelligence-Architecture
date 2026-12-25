# Related external result: arithmetic VP versus VNP

**Classification:** externally published and Lean-formalized arithmetic-complexity result; not a proof of Boolean P versus NP and not an IMIA independent reproduction.

## Exact scope

At OpenAI Math repository commit `25d68c071b4859f800ddbe07a3d51f37830104d2`, the November 24, 2026 family-379 formalization claims, over every field (F),
[
\mathrm{VF}(F)\subsetneq\mathrm{VBP}(F)\subsetneq\mathrm{VP}(F)\subsetneq\mathrm{VNP}(F).
]
The relevant formal development is `lean/OAI/Computability/VPVNP/Separation.lean`; the formalization guide is `lean/docs/379.md`.

The theorem `OAI.Computability.VPVNP.vp_ne_vnp` states strict separation of the arithmetic classes as defined in that development. The guide describes polynomial bounds on variables and total degree, arithmetic circuits with addition/subtraction/multiplication gates, and a VNP witness-sum definition. The manuscript's quantitative border-circuit bound for the grid family is not fully formalized; the guide distinguishes that stronger manuscript bound from the exact circuit lower bounds formalized in Lean.

## Why this does not solve P versus NP

Arithmetic circuits compute formal polynomials over fields and extensions. Boolean circuits and deterministic/nondeterministic Turing machines compute Boolean functions/languages. A proof that VP differs from VNP does not, without an additional transfer theorem, imply that P differs from NP. The sources inspected state no such transfer.

## Research value

The result is a serious source of possible lower-bound techniques: explicit hard families, state-sum constructions, diagonalization, and border/exact circuit distinctions. The research task is to identify which parts can be translated to Boolean computation without losing uniformity, model coverage, or superpolynomial strength, and to prove any required translation theorem.

## Provenance and assurance

- Repository: https://github.com/openai/math
- Pinned commit: `25d68c071b4859f800ddbe07a3d51f37830104d2`
- Formal theorem: https://github.com/openai/math/blob/25d68c071b4859f800ddbe07a3d51f37830104d2/lean/OAI/Computability/VPVNP/Separation.lean
- Formalization scope: https://github.com/openai/math/blob/25d68c071b4859f800ddbe07a3d51f37830104d2/lean/docs/379.md
- Manuscript summary: https://github.com/openai/math/blob/25d68c071b4859f800ddbe07a3d51f37830104d2/preprints/Paths-trees-and-grids-separate-Valiants-hierarchy-November-24-2026/README.md

IMIA has not independently rebuilt or replayed this Lean development. No Boolean P/NP target obligation is discharged.
