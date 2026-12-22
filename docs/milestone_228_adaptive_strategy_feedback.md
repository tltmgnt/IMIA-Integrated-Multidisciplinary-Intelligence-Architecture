# IMIA Milestone 228 — Adaptive Strategy Feedback and Resource Reallocation

## Purpose
Feed experiment outcomes and researcher feedback back into the Milestone 227 strategy portfolio without treating caller-reported results as verified evidence.

## Evidence states
- `VERIFIED`: eligible for verified-yield calculations and bounded priority proposals; requires evidence references.
- `UNVERIFIED`: recorded for review only; cannot alter priority.
- `REJECTED`: retained in the audit counts; cannot alter priority.
- `MISSING`: explicit missing-observation state; cannot alter priority.

A caller-provided evidence reference is not authenticated by this engine. A verified state is a declared input, not independent proof that the underlying evidence is authentic or reproducible.

## Feedback and control
- Links every observation to a known Milestone 227 candidate.
- Tracks outcome, expected/actual information yield, actual resource use, counterexample references, and researcher feedback.
- Proposes bounded priority deltas (maximum absolute value 10).
- Verified regression or counterexample proposes a reduction; verified high-yield improvement proposes an increase; no verified observation yields no adjustment.
- Proposed reallocation order is advisory. Priority deltas are applied only when the caller records explicit human approval.
- This milestone does not execute experiments, change resource allocations in external systems, or mark tasks complete.

## Integrity and safeguards
- Stores source strategy and observation SHA-256 digests.
- Validates duplicate and unknown observation IDs, evidence requirements, and adjustment bounds.
- Preserves `proof_validity=NOT_VERIFIED`, `theorem_resolution=NOT_ASSESSED`, and `claim_state_mutated=false`.

## Validation
Twelve synthetic tests are authored for evidence gating, human approval, adverse outcomes, validation errors, digest integrity, and proof-state protection. Execution must be confirmed separately.
