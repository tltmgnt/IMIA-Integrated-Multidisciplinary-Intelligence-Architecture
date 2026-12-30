# FI-023 — Durable approval-policy anti-rollback state

## Gap

FI-022 verifies a root-signed approval-policy snapshot against a caller-provided
sequence and predecessor digest. It does not persist the accepted head. A caller
that loses or rolls back its pin can otherwise re-present an older valid prefix.

## Implementation

`imia.approval_policy_state` adds a SQLite-backed, per-root approval-policy
head. Acceptance is serialized with `BEGIN IMMEDIATE`, compares the local head
to the independently supplied pin, requires the exact next sequence, verifies
the FI-022 signature and predecessor, and commits the new head atomically.
The result returns the next external pin.

A separate read-only check detects local deletion, replacement, or rollback
when compared with the retained external pin. Tests cover genesis, successor
acceptance, stale pins, forks, wrong sequence, tampering, state loss, and invalid
pin shape.

## Trust boundaries

- SQLite durability is not rollback resistance. The external pin must be kept
  outside the database and advanced durably before the next policy is accepted.
- This increment does not implement a cloud KMS, TPM, hardware monotonic counter,
  independent witness quorum, distributed consensus, or cross-host synchronization.
- Root identity, trusted time, key custody, and operator authorization remain
  caller responsibilities.
- Successful tests establish software behavior for these cases, not production
  security or mathematical proof.
