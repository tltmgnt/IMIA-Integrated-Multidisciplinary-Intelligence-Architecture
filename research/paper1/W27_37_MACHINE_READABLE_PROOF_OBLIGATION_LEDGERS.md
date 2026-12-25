# W27.37 — Machine-readable proof-obligation ledgers

This package turns the W27.36 narrative audits into six structured, reviewable ledgers. Each ledger separates an established input from its hypotheses, licensed conclusion, non-conclusion, official target, missing bridge, obligations, and falsifiers.

## Status semantics
- `ESTABLISHED_INPUT`: a standard identity/theorem stated with its hypotheses; source-level verification is still required before formal proof submission.
- `OPEN_BRIDGE`: the implication needed to reach the unrestricted target is not proved here.
- `NOT_A_PROOF`: every ledger in this package is a research-control artifact, not a proof or solution.

## Files
- [Riemann](obligations/riemann-hypothesis.json)
- [P vs NP](obligations/p-vs-np.json)
- [Navier–Stokes](obligations/navier-stokes.json)
- [Yang–Mills](obligations/yang-mills-mass-gap.json)
- [BSD](obligations/birch-swinnerton-dyer.json)
- [Hodge](obligations/hodge-conjecture.json)

## Acceptance rules
1. Do not promote an established input beyond the conclusion it licenses.
2. Every imported theorem in a submitted proof must later be bound to an authoritative source/version and exact hypotheses.
3. Every open bridge must be discharged by a complete derivation or remain open.
4. No finite computation, numerical experiment, restricted family, or bounded replay is accepted as evidence for an unrestricted universal claim.
5. CI validates syntax/schema and repository integration only; it does not certify mathematical correctness or independent reproduction.
