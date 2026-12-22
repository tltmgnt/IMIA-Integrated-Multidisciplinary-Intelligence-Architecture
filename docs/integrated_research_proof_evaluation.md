# Integrated Research-to-Proof Evaluation

## Purpose

Milestone 169 adds a read-only integration layer across nine IMIA research and
proof-evidence components. Each component snapshot is bound to one problem,
claim, candidate, formal statement version/digest, and source digest.

## Integrated components

1. Structural decomposition
2. Hypothesis evolution
3. Proof-strategy adaptation
4. Agent coordination
5. Computational execution
6. Lean kernel attestation
7. Independent replay
8. Independent mathematical review
9. External proof audit

The integration engine accepts component assessment snapshots and checks
coverage, completion, exact binding consistency, duplicate/missing components,
and propagated blockers. It produces a deterministic, SHA-256 integrity-checked
report.

## Decision semantics

`READY_FOR_FINAL_HUMAN_REVIEW` means all nine component snapshots were supplied
as `RECORDED_COMPLETE`, their declared bindings match, and no blockers remain.
It is a workflow-readiness result only. It does not assert that the underlying
evidence was independently inspected or that a theorem is true.

`INCOMPLETE_OR_BLOCKED` indicates missing components, stale bindings,
non-complete states, or propagated blockers.

## Safety and trust boundaries

The component evidence digests and states are caller-supplied snapshots. This
module does not itself execute any upstream component, inspect evidence files,
authenticate agents/reviewers/runners, launch Lean, or verify a proof artifact.
A component marked complete is not equivalent to a verified theorem.

Every report preserves `proof_validity=NOT_VERIFIED`,
`theorem_resolution=NOT_ASSESSED`, and `claim_state_mutated=false`.
The module does not update claim, candidate, or theorem state.
