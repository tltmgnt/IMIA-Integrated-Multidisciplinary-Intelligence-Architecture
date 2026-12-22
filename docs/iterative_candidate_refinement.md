# Milestone 139 — Iterative candidate refinement

The refinement registry appends immutable, versioned revisions of explicitly
provided candidate statements. It records lineage, source digest, and explicit
feedback references while retaining every prior revision.

## Workflow

1. Register an explicit candidate statement and its source SHA-256 digest.
2. Review the candidate and record feedback using one of:
   - `COUNTEREXAMPLE`
   - `STRUCTURAL_GAP`
   - `INCONCLUSIVE`
   - `REJECTED`
   - `INDEPENDENT_SUPPORT`
3. Supply a revised statement explicitly and append it as a child revision.
4. Inspect the complete lineage and feedback references before any independent
   verification process.

## Integrity rules

- Revisions are append-only values; a refinement never edits its parent.
- Every child retains the problem identity and source digest of its parent.
- Revision numbers increase by exactly one along each parent edge.
- Feedback must include a non-empty evidence reference.
- Duplicate deterministic revisions are rejected.
- Invalid feedback types, unknown parents, and malformed source digests fail closed.

## Verification boundary

All revisions remain `CANDIDATE_ONLY` with `proof_validity=NOT_VERIFIED`.
An `INDEPENDENT_SUPPORT` feedback label is only a reference to a review record;
it does not constitute acceptance or a proof certificate. This module does not
generate revised mathematics, execute Lean or another prover, or mutate the
proof-obligation registry.

## Test

`python -m unittest discover -s tests -p test_candidate_refinement.py -v`
