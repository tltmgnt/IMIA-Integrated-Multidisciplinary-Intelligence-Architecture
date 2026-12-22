# IMIA Milestone 202 — Persistent Blocker Registry and Remediation Work Queue

## Objective

Add an append-only, event-sourced registry to the Milestone 201 BLOCK/UNBLOCK controller. Preserve blocker history, task ownership, evidence submissions, gate reassessments, and resolution events without mutating earlier records.

## Architecture

- `PersistentBlockerRegistry` appends immutable events with contiguous sequence numbers, unique event IDs, predecessor hashes, and SHA-256 event digests.
- `open_assessment` converts Milestone 201 blockers into durable blocker-open events.
- `assign_task` records an assignee without overwriting earlier assignments.
- `record_evidence` stores a validated evidence record as a submission; submission alone never resolves a blocker.
- `reassess_gate` delegates signature and organization-diversity decisions to Milestone 201's `assess_unblock`. Only an accepted remediation appends a separate resolution event.
- `snapshot` derives current task state by replaying the complete event stream.
- `export_json` and `from_json` support caller-managed durable storage and verify the full hash chain on import.
- `reconcile_six_problem_registry` reports all six canonical open problems in order; missing registries remain explicitly blocked.

## Event types

1. `BLOCKER_OPENED`
2. `TASK_ASSIGNED`
3. `EVIDENCE_RECORDED`
4. `GATE_REASSESSED`
5. `BLOCKER_RESOLVED`

No event deletion or in-place update API is provided. A correction must be represented by a new event.

## Acceptance criteria

- Event IDs are unique and sequence numbers contiguous.
- Every event binds to one of the six canonical open Millennium problems.
- Every event digest binds its payload and predecessor digest.
- Tampering, reordering, truncation with invalid sequence, and duplicate IDs are rejected.
- Evidence submissions do not automatically clear blockers.
- Reassessment uses the Milestone 201 trust-gated verifier contract.
- A gate is resolved only after Milestone 201 returns `REMEDIATION_ACCEPTED`.
- Export/import preserves the exact event stream and verifies it on restoration.
- Missing problem registries remain blocked in portfolio reconciliation.

## Persistence and trust boundaries

This module supplies a deterministic persistence format, not a hosted database, filesystem writer, distributed consensus protocol, access-control system, trusted timestamp service, or hardware-backed tamper-proof log. The caller must persist exported bytes to durable storage, protect write access, retain backups, and coordinate concurrent writers. A SHA-256 chain detects accidental or unauthorized modification only when a trusted chain head is retained independently; an attacker able to rewrite the entire file can recompute hashes.

Reviewer signatures and organization independence remain dependent on the external verifier configured for Milestone 201. Evidence submission is not evidence acceptance. A cleared remediation gate is not theorem proof acceptance. The invariant remains:

- `proof_validity=NOT_VERIFIED`
- `theorem_resolution=NOT_ASSESSED`
- `claim_state_mutated=false`

## Tests

Twenty-seven synthetic unit tests cover event sequencing, uniqueness, append-only behavior, assignment, evidence submission, fail-closed reassessment, export/import, tamper detection, six-problem coverage, and proof-state invariants. Tests are authored but must be executed by CI or a local test runner before any passing status is claimed.
