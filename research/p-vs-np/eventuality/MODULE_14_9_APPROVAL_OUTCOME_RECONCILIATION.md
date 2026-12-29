# Module 14.9 — Approval Outcome Reconciliation

**Status: IMPLEMENTED — EXACT-HEAD VERIFICATION PENDING**

## Purpose

Module 14.8 adds a durable one-time approval-consumption guard. The guard database and ResearchEventStore remain separate SQLite databases, so they do not share one atomic transaction. Module 14.9 introduces a pure, read-only classifier for observations from those stores.

## Outcomes

- `NO_DURABLE_OBSERVATION`: neither receipt was supplied; require authoritative reads before any retry decision.
- `CONSUMED_WITHOUT_TRANSITION`: a durable consumption exists without a matching transition; keep the approval consumed and require a newly issued approval.
- `TRANSITION_WITHOUT_CONSUMPTION`: a transition exists without a consumption receipt; quarantine for operator review.
- `REQUEST_DIGEST_CONFLICT`: both receipts exist but bind different requests; quarantine.
- `CONSISTENT_CONSUMPTION_AND_TRANSITION`: both receipts bind the same approval and request digest.

## Safety properties

The classifier is pure and read-only. It does not mutate either store, roll back a consumption, authorize a retry, promote evidence, or establish scientific truth. Absence of a receipt is not proof of absence unless the caller has completed and verified an authoritative read.

## Limitations

This increment does not make the two SQLite databases one distributed transaction, authenticate the storage operator, or automatically repair inconsistent state. It is a deterministic classification boundary to support later operator-led recovery and testing.
