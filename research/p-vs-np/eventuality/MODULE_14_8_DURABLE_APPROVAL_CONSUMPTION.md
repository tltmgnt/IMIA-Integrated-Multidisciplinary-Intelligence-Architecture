# Module 14.8 — Durable Cross-Instance One-Time Approval Consumption

**Status: IMPLEMENTED — EXACT-HEAD VERIFICATION PENDING**

## Root cause and gap

Module 14.7 atomically commits the TECT authorization intent and terminal event in the ResearchEventStore. The ApprovalRegistry, however, remains an in-memory ledger. Its process-local lock cannot serialize two independently restored registries, and a process interruption after consumption but before the ResearchEventStore batch commits can discard the in-memory consumption.

## Implementation

Added `DurableApprovalConsumptionGuard`, backed by SQLite:

- Uses `BEGIN IMMEDIATE` and a primary-key constraint on `approval_id` to serialize consumption across independent guard instances and processes sharing the same database.
- Persists the approval ID, request digest, consumer ID, and consumption timestamp.
- A matching second request is denied as `APPROVAL_ALREADY_CONSUMED`; reuse of the ID with a different request digest is denied as `APPROVAL_ID_CONFLICT`.
- Keeps signing keys and approval reasons out of the durable guard table.
- Exposes a read-only lookup for the durable consumption receipt.

`ApprovalRegistry` accepts an optional `durable_consumption_guard`. When configured, the existing approval signature and request-digest checks run first, then the durable guard must win before the local in-memory registry marks the approval consumed.

## Failure and concurrency semantics

- Separate registry instances restored from the same issued snapshot and configured with guard instances pointing to the same SQLite database can produce at most one successful consumption.
- A successful durable claim remains terminal after registry restart, even if the process died before the ResearchEventStore transition batch was committed.
- That last case intentionally fails closed: the approval may be spent without a corresponding TECT transition. Recovery requires a new independently issued approval; the durable tombstone is not automatically rolled back.
- The guard's SQLite transaction is atomic only within its shared database. All participating processes must use the same protected database path and trust the same storage authority.

## Assurance boundaries

- The guard is opt-in for backwards compatibility. An ApprovalRegistry constructed without it retains the prior process-local behavior and does not gain cross-process single-use guarantees.
- The guard does not issue or authenticate approvals. The existing ApprovalRegistry HMAC signature and host approver authorizer remain responsible for those checks.
- SQLite integrity is not tamper-proof storage. Database access control, backup, filesystem protection, and signing-key custody remain host responsibilities.
- This change does not make the ResearchEventStore and approval database one distributed atomic transaction. It chooses durable fail-closed consumption over possible approval reuse.
- No scientific-truth assertion, proof validation, or evidence promotion is performed.

## Regression coverage

- Durable consumption survives constructing a new guard instance.
- A different request digest cannot reuse a consumed approval ID.
- Eight independent guard instances racing on one approval produce exactly one winner.
- Six separate processes racing on one shared database produce exactly one winner.
- Two separately restored ApprovalRegistry instances sharing one guard database produce exactly one winner.
- A consumed approval remains denied after registry restart from an earlier issued snapshot.
- Invalid IDs, digests, consumers, and timestamps are rejected.
