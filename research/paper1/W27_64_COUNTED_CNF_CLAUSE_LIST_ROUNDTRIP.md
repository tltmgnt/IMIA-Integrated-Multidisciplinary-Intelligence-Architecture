# W27.64 — Counted CNF clause-list decoder round trip

## Objective

Compose the W27.63 clause-level parser law across an entire list of clauses,
while preserving an arbitrary unconsumed suffix and discharging the decoder's
per-clause variable-index guard from `CNFWellFormed`.

## Added formal results

- `cnfClause_all_indices_lt`: proves that every well-formed clause evaluates
  the decoder's executable range-check predicate to `true`.
- `decodeCNFClauses_encode_append`: proves that the counted clause-list
  decoder recovers the canonical encoding of a list of clauses and preserves
  any suffix, under the explicit per-literal range premise.

The new module is registered in the aggregate Lean target as
`IMIA.Complexity.CNFClauseListRoundTrip`.

## Assurance boundary

This increment proves the clause-list composition layer only. It does not yet
claim that the complete formula decoder round-trips, that arbitrary accepted
bitstrings preserve CNF semantics, or that the Rust implementation is
universally refined by Lean. The next obligation is to compose the two unary
formula headers with this clause-list theorem and derive the complete
well-formed formula round-trip.

## Verification

Acceptance requires exact-head CI, including the real Lean build, aggregate
formal target, Rust fixture bridge, and ResearchOS assurance workflows.
Rust tests and Lean kernel proofs remain separate evidence classes.
