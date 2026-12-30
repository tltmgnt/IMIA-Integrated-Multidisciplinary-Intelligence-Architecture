# FI-019 — Authoritative approval read outage and integrity failure semantics

## Purpose

FI-019 makes approval reconciliation distinguish an authoritative read that completed from one that could not be completed. A database outage, inaccessible path, missing schema, or integrity failure must never be converted into a missing approval receipt or an empty event history.

## Outcomes

- `AUTHORITATIVE_READ_UNAVAILABLE`: SQLite reports an operational read/open failure. `failed_source` identifies `approval_guard` or `event_store`.
- `AUTHORITATIVE_READ_INTEGRITY_FAILURE`: the guard reports a database integrity/verification failure, or the event store reports a verified-history integrity failure.
- `AUTHORITATIVE_READ_FAILED`: the event store reports another known store-level failure.
- All these outcomes quarantine read-only, set `retry_authorized=false`, `evidence_promoted=false`, and `storage_mutated=false`.
- The snapshot assurance is `AUTHORITATIVE_READ_NOT_COMPLETED`; it is not an absence result.

## Recovery policy

This evaluator does not retry, reopen, repair, recreate, or mutate either store. An operator may restore the service or storage under its own controlled procedure, then initiate a new read-only reconciliation. A successful later read is a new observation; it does not retroactively establish what was present during the outage and does not authorize replay of a pending transition.

## Scope and limitations

Tests use deterministic local SQLite path failures and integrity faults. They do not simulate network partitions, power loss, filesystem durability, cross-host failover, distributed snapshots, stale host key policy, or atomic coordination between the approval database and event journal. The two stores are still read sequentially, not under a shared cross-database transaction. No retry, authorization, or evidence promotion is inferred.
