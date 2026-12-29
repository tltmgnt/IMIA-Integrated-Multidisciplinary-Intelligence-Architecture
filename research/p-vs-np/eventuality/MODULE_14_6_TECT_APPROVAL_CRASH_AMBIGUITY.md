# Module 14.6 — TECT-X Approval-Consumption Crash Ambiguity

**Status: IMPLEMENTED — VERIFICATION PENDING**

## Failure model

The TECT-X lifecycle writes an authorization intent to ResearchEventStore, then consumes a one-time approval in ApprovalRegistry, then appends a transition containing the consumed approval snapshot. These are separate persistence operations and do not share an atomic transaction.

A process death between approval consumption and the final transition append leaves only the pre-consumption intent in the event store. On restart, the restored ApprovalRegistry snapshot can show the approval as ISSUED even though the prior process consumed it in memory. The journal therefore cannot prove whether consumption occurred.

## Correctness decision

Treat every intent-only pending authorization as **ambiguous**, not resumable. Recovery must not call consume again. It fails closed and requires manual reconciliation and a newly issued independent approval. Direct attempts to retry an existing intent are also rejected unless an explicit internal recovery override is used; the recovery entry point no longer uses that override.

This intentionally sacrifices automatic recovery for safety. It can abandon an approval that was never consumed, but it prevents the system from silently reusing an approval that may already have been consumed.

## Scope and limitations

- No atomic transaction is introduced across ApprovalRegistry and ResearchEventStore.
- No claim transition or evidence promotion is inferred from an unresolved intent.
- This change does not establish approver identity or scientific truth.
- A future stronger design may move approval consumption into the same durable transaction boundary as the TECT event, or introduce a durable transactional approval store.

## Regression evidence required

- Interruption before consumption: recovery refuses automatic retry.
- Interruption after consumption but before final transition: terminal approval is not reused.
- Direct retry of an intent-only authorization is rejected.
- Existing successful transition, expiry, revocation, audit-chain, replay, and catalog tests remain passing.

Exact-head hosted CI and any independent reproduction will be recorded only after they actually complete.
