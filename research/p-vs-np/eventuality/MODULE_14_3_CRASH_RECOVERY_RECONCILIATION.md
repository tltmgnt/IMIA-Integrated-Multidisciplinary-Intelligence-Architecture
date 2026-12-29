# Module 14.3 — Crash Recovery and Event-Chain Reconciliation

## Objective

Provide a deterministic, read-only diagnosis of persisted ResearchEventStore session state after an interrupted process, uncertain write outcome, or suspected database inconsistency.

## Observed storage contract

ResearchEventStore uses SQLite WAL mode and FULL synchronous writes. Each append runs in a write transaction, inserts one event, and advances the session head in the same transaction. The persisted head includes both event count and digest, allowing suffix truncation to be detected.

## Implementation

- Add `ResearchEventStore.reconcile_session(session_id)`.
- Inspect the session head and ordered event rows without changing either.
- Verify contiguous sequence numbers, JSON shape, previous-digest links, event digests, row digests, event count, and stored head digest.
- Distinguish an empty session from inconsistent state.
- Return the verified prefix length and stable issue codes.
- Mark inconsistent sessions `QUARANTINE_READ_ONLY`; do not repair or rewrite them automatically.

## Recovery policy

SQLite transaction atomicity means an interrupted append should commit as a complete transaction or roll back. The reconciliation method diagnoses the durable state visible after reopening; it does not attempt to reconstruct an uncommitted transaction from guesses.

If a session is inconsistent, preserve the original database and WAL files, stop appending to that session, retain a forensic copy under operator-controlled procedures, and investigate against independent backups or externally anchored digests. A verified prefix is diagnostic evidence only; it is not permission to discard a suffix or rebuild a head.

## Required assurance boundaries

- No row deletion, mutation, head reconstruction, or automatic truncation.
- No claim that a clean hash chain proves source authenticity or scientific truth.
- No promotion of candidate evidence and no TECT-X state transition.
- Corruption and crash simulations must not be described as proof of power-loss durability on every filesystem or hardware stack.

## Tests

Cover clean chains, empty sessions, suffix deletion, invalid JSON, digest mutation, missing session heads, and byte-preservation of corrupted rows and heads.

## Status

Implemented in PR #1043. Completion requires exact-head CI and review of the resulting workflow evidence.
