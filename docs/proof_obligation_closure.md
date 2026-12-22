# Proof-Obligation Closure and Dependency Resolution

## Purpose
Milestone 183 connects bounded Lean tactic-search reports to an explicit proof-obligation dependency graph. It computes the root claim's reachable obligation closure, checks exact statement/source bindings, propagates unresolved dependencies, and reports evidence coverage.

## Input
Each immutable `ObligationSpec` declares:
- obligation ID and target claim ID;
- canonical problem ID;
- statement ID, version, and SHA-256 digest;
- source SHA-256 digest;
- prerequisite obligation IDs;
- declared assumptions.

The caller explicitly maps each obligation ID to one unique `LeanTacticSearchReport.search_id`. Search reports are validated using the Milestone 182 report validator. A report cannot be reused for multiple obligations.

## Assessment
The evaluator:
1. validates obligation identities, digests, dependency references, and unique IDs;
2. rejects cycles and cross-problem dependencies (which require a separately reviewed transfer);
3. finds all obligations reachable from roots mapped to the requested claim;
4. requires exact problem, statement ID/version/digest, and accepted candidate source digest correspondence;
5. requires one Lean-accepted candidate in each search report;
6. propagates any missing, mismatched, rejected, timed-out, or unresolved dependency through all dependent obligations;
7. reports missing and unresolved obligations, blocked dependency pairs, declared assumptions, and evidence coverage.

Disconnected obligations are excluded from the requested claim's closure; callers must not interpret that as their completion.

## Decisions
- `PROOF_OBLIGATION_CLOSURE_BLOCKED`: one or more reachable obligations lack matching Lean execution evidence or depend on an unresolved prerequisite.
- `ALL_REACHABLE_OBLIGATIONS_HAVE_LEAN_EVIDENCE_REQUIRES_PROOF_REVIEW`: each reachable obligation has an exact-bound Lean-accepted search result and all dependencies have matching execution evidence.

The second decision is a review handoff, not formal proof discharge or mathematical acceptance. It deliberately avoids the word "closed" as a claim that the theorem has been proved.

## Integrity and trust boundaries
Search reports retain their own integrity digests. The closure report has a deterministic SHA-256 digest and preserves `proof_validity=NOT_ASSESSED`, `theorem_resolution=NOT_ASSESSED`, and `claim_state_mutated=false`.

The module does not independently inspect Lean source bytes, authenticate reviewers or execution environments, verify proposition equivalence, inspect imported axioms, or establish that the obligation graph is mathematically complete. Source and statement digests are caller-provided bindings. A Lean-accepted declaration remains subject to proof-integrity review, assumption/axiom audit, independent reproduction, and human mathematical review.

## Tests
Synthetic tests cover complete and incomplete closures, dependency propagation, exact statement/source mismatches, cycles, missing dependencies, cross-problem edges, duplicate IDs, report reuse, disconnected obligations, report tampering, and non-promotion invariants.
