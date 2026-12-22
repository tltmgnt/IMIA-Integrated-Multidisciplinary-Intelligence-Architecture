# Bounded Lean Tactic-Search Orchestration

## Purpose
Milestone 182 adds a bounded orchestration layer for trying multiple reviewed Lean formalization/tactic alternatives against one exact theorem statement. It uses the existing G6 candidate execution record and Lean sublemma runner. The orchestrator is a search controller, not a tactic synthesizer.

## Input contract
Each candidate binds:
- candidate and strategy identifiers;
- canonical problem identifier;
- exact statement ID, version, and SHA-256 digest;
- source path and source SHA-256 digest;
- Lean project directory;
- reviewed Lean specification manifest, including proposition and reviewer attestation;
- deterministic integer priority.

All candidates in one search must bind the same problem and exact statement. Candidate IDs must be unique. The reviewed specification must bind the exact source path and digest.

## Search behavior
Candidates are ordered deterministically by (priority, strategy ID, candidate ID). The controller:
1. validates every candidate and its digest;
2. applies a configurable maximum attempt count (1–100);
3. calls the existing G6 runner with a per-attempt timeout (1–600 seconds);
4. verifies the returned execution-record digest and candidate/source/specification bindings;
5. classifies LEAN_ACCEPTED, LEAN_REJECTED, or TIMEOUT;
6. stops executing further candidates after the first LEAN_ACCEPTED result;
7. records unattempted candidates as NOT_RUN_AFTER_ACCEPTANCE or NOT_RUN_BUDGET.

The default runner invokes the existing local Lean execution path. A custom runner can be injected for controlled integration tests. Production deployments must provide appropriate process isolation, resource limits, trusted project dependencies, and execution provenance.

## Decisions
- `LEAN_CANDIDATE_ACCEPTED_REQUIRES_PROOF_REVIEW`: one candidate was accepted by the configured Lean runner; downstream proof-integrity, axiom, dependency, statement-equivalence, and independent-review gates remain mandatory.
- `SEARCH_EXHAUSTED_WITHOUT_ACCEPTED_CANDIDATE`: all candidates within the supplied search list were attempted without Lean acceptance.
- `SEARCH_BUDGET_EXHAUSTED_WITHOUT_ACCEPTED_CANDIDATE`: the attempt limit left candidates unexecuted and no candidate was accepted.

## Integrity and safeguards
Candidate, attempt, and report records use deterministic SHA-256 digests. The report validates attempt ordering, execution counts, budget bounds, statuses, and proof-state invariants. Execution records must match the exact candidate ID, source digest, and reviewed specification ID.

## Limitations
- This milestone does not generate tactic scripts, mutate Lean source, synthesize proof terms, or automatically decompose a theorem into subgoals.
- It searches only caller-supplied, reviewed, source-bound candidate alternatives.
- The Lean runner executes in the configured local environment; this module does not create a sandbox or independently measure CPU, memory, or wall-clock enforcement.
- A Lean accepted declaration is not necessarily equivalent to the intended mathematical claim. Imports, axioms, dependencies, proposition semantics, and proof artifact still require independent audit.
- The search controller does not prove originality, completeness, or a Millennium Problem solution.
- No claim or theorem state is promoted.

All reports preserve `proof_validity=NOT_ASSESSED`, `theorem_resolution=NOT_ASSESSED`, and `claim_state_mutated=false`.

## Tests
Synthetic tests cover deterministic ordering, accept/reject/timeout outcomes, stop-after-acceptance, attempt budgets, exact statement/source/specification binding, tampered records, invalid limits, report integrity, and non-promotion invariants.
