# R25-14 — Initial Lean deletion-preservation obligation

**Status:** implementation drafted; pinned Lean build and theorem audit pending.  
**Scope:** one abstract DRAT state transition only. This is not a complete DRAT soundness theorem.

## Implemented formal object

`formal/lean/IMIA/Complexity/DRATDeletionSoundness.lean` defines `deleteFirstClause`, which removes the first matching clause occurrence from a finite list-backed clause database. Later duplicate occurrences remain in order.

It states and proves two lemmas:

- `deleteFirstClause_mem`: every clause in the post-deletion database was present in the pre-deletion database.
- `deleteFirstClause_preserves_satisfiability`: if the pre-deletion database has a satisfying assignment, the same assignment satisfies the post-deletion database.

The module is imported by `formal/lean/IMIA.lean` so the pinned aggregate build includes it.

## Why this is the first bounded step

DRAT deletion removes a constraint from the active database. Removing one clause occurrence cannot invalidate an existing model; therefore deletion preserves satisfiability in the forward direction. The list-backed operation preserves multiplicity and models a single-occurrence deletion rather than collapsing all equal clauses.

## Explicit non-claims

This module does not establish:
- the soundness of RUP or RAT additions (RUP is addressed by a separate existing module; RAT preservation remains open);
- correctness of the Rust or C++ deletion implementation;
- equivalence between byte parsing and Lean objects;
- complete DRAT sequence soundness;
- unrestricted DRAT compatibility;
- any P-vs-NP result.

## Verification ledger

| Check | Status |
|---|---|
| Source added on isolated R25 branch | PASS |
| Aggregate Lean import added | PASS |
| Pinned `lake build` on exact head | PENDING |
| Theorem/assumption audit | PENDING |
| Independent clean-checkout build | PENDING |
| Rust-to-Lean refinement | NOT IMPLEMENTED |

Do not promote R25-14 or R25-16 based on source presence. The next formal step is RAT satisfiability preservation, followed by a sequence-level theorem that composes RUP additions, RAT additions, and deletions while retaining explicit assumptions.
