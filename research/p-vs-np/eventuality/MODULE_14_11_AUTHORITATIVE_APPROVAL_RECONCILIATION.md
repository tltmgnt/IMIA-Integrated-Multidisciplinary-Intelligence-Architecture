# Module 14.11 — Authoritative Approval Reconciliation

**Status: IMPLEMENTED — EXACT-HEAD VERIFICATION PENDING**

## Purpose

Module 14.10 required caller-supplied completeness and integrity flags. This module replaces those attestations in the reconciliation path with direct reads from the existing durable approval guard and ResearchEventStore.

## Implementation

- DurableApprovalConsumptionGuard.verified_lookup runs SQLite PRAGMA integrity_check and reads the approval receipt within the same read transaction.
- ResearchEventStore.read_events reads and verifies the complete session history against sequence numbers, event digests, hash-chain links, and the stored session head.
- The adapter selects terminal TECT_X_TRANSITION_RECORDED events for the exact approval ID and maps the recorded approval request digest into the reconciliation contract.
- Multiple terminal transitions for one approval are quarantined as ambiguous.
- Read and integrity failures propagate; they are never silently converted into missing receipts.

## Safety boundaries

This does not create a distributed transaction, mutate either store, authorize retries, authenticate the storage operator, or establish scientific truth. SQLite integrity checks detect structural corruption, not malicious tampering by a privileged storage owner. ResearchEventStore hash-chain verification likewise depends on the integrity of its stored head and trusted storage boundary.

## Acceptance criteria

- Empty, complete, verified stores classify as no durable observation.
- A durable consumption without a terminal transition remains consumed and requires a new approval.
- An incomplete/corrupt read cannot be interpreted as absence.
- Duplicate terminal transitions are quarantined.
- No retry, evidence promotion, or state transition is authorized.
