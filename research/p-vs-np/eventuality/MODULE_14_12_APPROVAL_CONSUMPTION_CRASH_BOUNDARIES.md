# Module 14.12 — Approval Consumption Crash-Boundary Verification

**Status: IMPLEMENTED — EXACT-HEAD VERIFICATION PENDING**

## Objective

Exercise the durable approval consumption boundary under injected process interruptions. The durable SQLite guard and the ApprovalRegistry's in-memory projection are separate state holders; the tests make their ordering and recovery behavior explicit.

## Fault-injection cases

1. **Failure before durable commit:** the guard raises before inserting a receipt. The verified lookup remains absent, the in-memory approval remains ISSUED, and a restarted registry can consume it.
2. **Failure immediately after durable commit:** the guard commits the consumption receipt and then raises before returning to ApprovalRegistry. The current process still projects ISSUED, but verified durable lookup proves consumption. A restarted registry cannot consume the approval again.

## Invariant

`DurableConsumption(approval_id) = true` implies `Reusable(approval_id) = false`, even when the caller did not receive a successful return value.

The test suite deliberately exposes the intermediate in-process projection mismatch after the post-commit fault. It verifies non-reuse, not automatic convergence of the stale in-memory projection.

## Safety boundaries

- A missing receipt is used to permit a retry only after a successful integrity-checked authoritative lookup.
- A committed receipt remains terminal across registry restart.
- These tests do not simulate power-loss hardware, filesystem cache behavior, SQLite corruption, malicious storage operators, or distributed network partitions.
- They do not establish TECT transition completion, evidence promotion, or scientific correctness.

## Next unresolved gap

Add an explicit ApprovalRegistry recovery operation that rebuilds or quarantines its in-memory status from the verified durable receipt and signed audit history. It must not fabricate a missing audit event or infer transition completion from consumption alone.
