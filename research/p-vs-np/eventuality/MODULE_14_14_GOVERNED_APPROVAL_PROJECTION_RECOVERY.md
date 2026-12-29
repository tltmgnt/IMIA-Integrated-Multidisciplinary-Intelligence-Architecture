# Module 14.14 — Governed Approval Projection Recovery

**Status:** IMPLEMENTED — EXACT-HEAD HOSTED VERIFICATION PENDING  
**Workstream:** IMIA Ω∞ / Universal Eventuality Engineering  
**Predecessor:** Module 14.13 — Read-only durable approval projection reconciliation

## Objective

Close the post-commit/pre-audit projection gap only through a new, explicitly authorized recovery observation. Never recreate or backdate the historical `APPROVAL_CONSUMED` event.

## Design

The new `ApprovalRegistry.recover_durable_consumption(approval_id, recovered_by, now)` operation:

1. Runs the Module 14.13 read-only reconciliation first.
2. Proceeds only for `DURABLE_CONSUMPTION_AHEAD_OF_REGISTRY`.
3. Requires a separately configured host callback, `authorize_recovery(actor, request_digest)`. The ordinary approval-issuance authorizer is not implicitly sufficient.
4. Re-reads the durable receipt through `verified_lookup` after authorization and validates its identity, request digest, consumer and timestamp.
5. Appends a new `APPROVAL_CONSUMPTION_RECOVERY_RECORDED` event with the original receipt timestamp, receipt digest, recovery actor and recovery-observation timestamp.
6. Updates the local projection to `CONSUMED` only after the recovery event has been appended.

A repeated call against an already consistent state is a no-op. Missing receipts, digest conflicts, malformed receipts and unavailable durable storage do not result in projection promotion.

## Replay semantics

The recovery event is a distinct terminal lifecycle event. Snapshot replay recognizes it as a consumed projection while preserving both timestamps:

- `consumed_at`: the original time recorded in the durable SQLite receipt.
- `recovered_at`: the later time at which an authorized operator recorded the recovery observation.

The event chain and recovery snapshot HMAC protect the new observation. Replay validates the recovery actor field, timestamp ordering and durable receipt digest shape. Replay does not claim to independently re-query the durable store; the reconciliation operation performs that check.

## Acceptance tests

- Post-commit interruption followed by authorized recovery.
- Recovery event type is distinct from historical consumption.
- Original receipt timestamp and later recovery timestamp remain distinct.
- Recovery snapshot restores a consumed projection and reconciles consistently against the durable receipt.
- Unauthorized recovery leaves the original snapshot and projection unchanged.
- Missing receipt does not create a recovery event.
- Already-consistent state is idempotent and does not append another event.

## Safety boundaries

- No historical event fabrication or backdating.
- No automatic recovery when no dedicated recovery authorizer is configured.
- The host callback must enforce the organization's actual recovery role, identity and separation-of-duties policy; the library cannot authenticate that policy by itself.
- SQLite integrity checking and the receipt digest do not protect against a malicious privileged database owner.
- Recovery does not prove that a TECT transition, evidence promotion, scientific validation or downstream action occurred.
- Recovery is append-only within the registry audit chain, but it is not a distributed transaction with SQLite. A crash after the recovery event is appended is handled by replay; a crash before append leaves the durable receipt available for another governed attempt.

## Verification record

Implementation branch: `feat/module-14-14-governed-approval-projection-recovery`.

Exact-head hosted verification is pending. Do not mark this module complete until all required focused and assurance workflows for the final PR head have completed and their results have been inspected.
