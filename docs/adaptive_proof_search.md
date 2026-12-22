# Adaptive Proof-Search and Formal Verification Integration

## Purpose
Milestone 179 connects the deterministic proof-strategy recommendation layer to the existing reviewed-specification Lean runner. It routes an already prepared formalization source through the repository's candidate-specific execution record workflow.

## Execution sequence
1. Validate the discovery evaluation and proof-strategy adaptation report.
2. Require a selected strategy whose recommendation status is PROMISING.
3. Require exactly one formalization task for that strategy.
4. Validate the task digest and reviewed Lean specification manifest.
5. Match candidate, problem, statement ID/version/digest, and source digest to the current discovery binding.
6. Invoke the existing G6 candidate execution adapter, which calls the reviewed Lean sublemma runner.
7. Verify the returned execution record digest and candidate/source/specification binding.
8. Preserve accepted, rejected, and timed-out outcomes without promoting claim or proof state.

## Formalization task
A task binds task and strategy IDs; candidate and Millennium problem IDs; statement ID, version, and statement digest; source path and SHA-256; Lean project directory; and reviewed specification manifest. The manifest must bind the exact source path and digest. Its human reviewer attestation remains a declared review assertion; this module does not establish semantic equivalence between the proposition and the target Millennium statement.

## Decisions
- LEAN_ACCEPTED -> FORMAL_CHECK_RECORDED_REQUIRES_PROOF_REVIEW
- LEAN_REJECTED -> FORMAL_CHECK_REJECTED
- TIMEOUT -> FORMAL_CHECK_INCONCLUSIVE

Only the top selected PROMISING strategy is executed in one call. If there is no selected strategy, the task is absent, bindings are stale, or the execution record is invalid, the workflow fails closed.

## What this milestone does not do
- It does not generate proof tactics, synthesize Lean source, or conduct automated tactic search.
- It does not independently authenticate the reviewer or inspect the semantic correspondence of the reviewed proposition.
- It does not sandbox the Lean process or independently measure the toolchain.
- It does not prove that a declaration resolves the full Millennium Problem.
- LEAN_ACCEPTED means Lean accepted the exact encoded declaration under the configured local project; imports, axioms, assumptions, theorem statement, and proof dependencies still require review.

Every result preserves proof_validity=NOT_ASSESSED, theorem_resolution=NOT_ASSESSED, and claim_state_mutated=false.

## Tests
Synthetic tests cover accepted/rejected/timed-out execution, no selected strategy, non-promising strategy, missing task, candidate/statement mismatch, tampered execution records, duplicate tasks, task digest tampering, and non-promotion invariants.
