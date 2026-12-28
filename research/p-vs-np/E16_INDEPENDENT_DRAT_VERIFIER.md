# E16: independent executable DRAT verification

## Objective

Add a separately implemented C++17 DRAT checker to reduce common-mode implementation risk in the Rust UNSAT-certificate path.

## Implementation boundary

The C++ checker independently parses DIMACS and text-DRAT tokens, performs unit propagation for RUP, checks RAT additions using the first literal as pivot, applies clause deletion, and requires derivation of the empty clause. It does not invoke or link the Rust checker.

## Evidence supplied

- Strict C++17 compilation (`-Wall -Wextra -Werror -pedantic`) in a dedicated GitHub Actions workflow.
- Positive fixtures for direct RUP contradiction, nontrivial RAT addition, deletion, and multiline token-stream parsing.
- Negative fixtures for a satisfiable source, truncated proof, out-of-range literal, and malformed token.

## Explicit limitations

This is a bounded text-DRAT profile, not a claim of complete DRAT-trim compatibility. It does not yet bind the exact input digest to a trusted expected value, emit a provenance dossier, or establish a formal refinement theorem. Differential agreement on fixtures is not a proof of checker correctness. Before broader acceptance, compare against a pinned independent reference such as drat-trim and expand conformance tests for duplicate source clauses, repeated deletions, absent deletions, comments, empty clauses, and post-empty records.

## Acceptance gate

Do not label this capability production-ready or fully assured until the exact PR head passes CI, fixtures are independently reproduced, reference-checker comparisons are recorded, and Lean soundness/refinement obligations are separately discharged. No result here implies P != NP.