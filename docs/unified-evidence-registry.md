# Unified evidence registry

The registry dispatches two explicitly versioned checks: finite-predicate-v1
(existing finite check adapter) and zeta-integer-tail-v1 (exact rational
series bound). Call execute(candidate, manifest), then replay(candidate,
record). Candidate is a Review. The manifest must identify that candidate.
The series check requires the exact registered statement from rh_ledger_evidence.
Finite predicates are toy checks; their correspondence to a statement is not
established. Replay recomputes the entire envelope, including review status,
and reports equality. It does not change the ledger or establish proof validity.

This is a dispatch interface, not a replacement for source catalog validation.
Use the source-linked ledger adapter separately to establish source linkage.
Hashes and matching computations do not authenticate sources or prove the
Riemann Hypothesis. The series bound is restricted to integer k >= 2.
