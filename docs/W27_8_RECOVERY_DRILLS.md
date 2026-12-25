# W27.8 — Recovery Drills and Rollback Detection

## Objective

Exercise the W27.5/W27.7 recovery boundary with deterministic fault injection, replay/rollback detection, digest-bound operator disposition, and retained report data. W27.8 is a testable recovery protocol model; it is not a production disaster-recovery execution service.

## Drill contract

run_recovery_drill requires a successfully verified W27.7 archive result, including its archive digest, head sequence, and head snapshot digest. It validates the local sequence/snapshot pair and compares snapshot digests as well as sequence numbers. Equal sequence numbers with different snapshot digests are classified as DIVERGED rather than synchronized.

The drill records four crash boundaries:

1. Before anchor commit.
2. After anchor commit but before archive copy.
3. After archive copy but before restore.
4. After restore but before reconciliation.

Each scenario reports whether a commit may have completed, whether an archive copy is available, the recovery classification, and whether operator review is required. It also detects repeated request IDs and restore attempts below a caller-supplied monotonic high-water mark. A restore at or above the high-water mark is not a rollback. The high-water mark is evidence supplied by the caller; this module does not provide tamper-resistant monotonic storage.

## Operator approval

approve_recovery_reconciliation records a disposition bound to the exact report SHA-256. A failed drill cannot receive APPROVE_RECONCILIATION. verify_operator_disposition detects report/disposition tampering and cross-report substitution.

A disposition is an auditable data record, not a digital signature, authenticated identity, authorization credential, or command to restore state. A separate policy-controlled service must authenticate the operator, check permissions, and execute any approved restore/CAS action. No automatic state mutation occurs here.

## Acceptance criteria

- All four crash boundaries represented in the report.
- Repeated request IDs are reported as replay indicators; an input containing no repeated IDs is a clean replay check, not a failed drill.
- A restore below the supplied high-water mark is detected as rollback.
- A restore at or above the high-water mark is not falsely classified as rollback.
- Local and archive sequence/digest pairs are validated; same-sequence digest disagreement is DIVERGED.
- A high-water mark below known local/archive state is rejected.
- Operator disposition is bound to the report digest.
- Failed drills cannot be approved.
- Reports and dispositions explicitly state that production state was not mutated and operator identity was not authenticated.

## Validation

Tests use genuine W27.5 Ed25519-signed receipts and a W27.7-verified archive. They exercise all crash boundaries, duplicate replay IDs, rollback detection, report tampering, approval gating, and fail-closed high-water checks.

## Deployment requirements not established by these tests

- A separately administered archive destination with independently controlled credentials.
- Durable retention, immutable/WORM policy, key custody, and independent periodic verification.
- A tamper-resistant monotonic high-water store.
- Actual process/host/database crash injection and restoration from the external archive.
- Authenticated, independently witnessed operator approval.
- A production recovery rehearsal with retained logs, timestamps, environment digests, and reviewer sign-off.

## Progress block

- Output ID: W27.8
- Implementation: IMPLEMENTED MODEL / PENDING EXACT-HEAD CI
- Validation: Unit tests pending exact-head CI; no production drill claimed.
- Evidence: src/imia/w27_8_recovery_drills.py, tests/test_w27_8_recovery_drills.py, this document.
- Results: Deterministic model checks only; no external retention or operational recovery measurements.
- Limitations: Fault injection models crash boundaries; it does not terminate a live process or restore a production database.
- Next action: Pass exact-head CI, then conduct a separately witnessed operational drill.
- Owner: IMIA maintainers
- Last updated: 2026-12-25
