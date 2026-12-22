# IMIA Milestone 205 — Final External Mathematical Certification Handoff

## Purpose

Consolidate exact-package evidence from nine gates into a fail-closed handoff dossier. The engine distinguishes workflow readiness from an actual external authority decision.

## Required gates

1. Statement identity and version binding.
2. Theorem-to-problem semantic equivalence.
3. Proof/source/project/toolchain artifact integrity.
4. Intended Lean kernel execution.
5. Independent reproduction.
6. External reviewer authentication.
7. Mathematical correctness review.
8. Adversarial challenge resolution.
9. Independent dossier audit.

Every receipt is bound to the exact candidate package SHA-256 and carries evidence and source-report digests. Missing, failed, or inconclusive gates are never silently promoted.

## Dispositions

- `READY_FOR_EXTERNAL_CERTIFICATION`: all nine gates have PASS receipts; this is readiness, not certification.
- `BLOCKED`: one or more required gate receipts are missing.
- `REJECTED`: at least one gate explicitly failed.
- `INCONCLUSIVE`: a required gate could not reach a defensible conclusion.
- A separately signed external authority decision may be recorded as accepted, rejected, or inconclusive. An accepted handoff remains `EXTERNAL_DECISION_ACCEPTED_REQUIRES_PROOF_STATE_AUTHORITY`; this module does not itself promote proof validity or theorem resolution.

## Trust boundary

The trusted signature verifier, identity and qualification registry, actual Lean runner, independent reproduction infrastructure, human semantic review, and external certification authority are not implemented here. Gate receipts are structured inputs and must be supplied by independently validated upstream systems. A digest proves byte consistency, not truth.

Invariant: `proof_validity=NOT_VERIFIED`, `theorem_resolution=NOT_ASSESSED`, `claim_state_mutated=false`.

## Tests

Twenty-four synthetic unit tests cover gate completeness, missing/failed/inconclusive states, package binding, signature verification, report integrity, external decisions, and six-problem portfolio aggregation. Authored tests are not represented as executed or passing.
