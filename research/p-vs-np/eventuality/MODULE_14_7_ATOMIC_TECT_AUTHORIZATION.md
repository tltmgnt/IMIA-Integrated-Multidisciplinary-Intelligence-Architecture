# Module 14.7 — Atomic TECT Authorization and Transition Commit

**Status: IMPLEMENTED — EXACT-HEAD HOSTED CI VERIFIED; MERGED**

## Root cause

Module 14.6 correctly failed closed on a durable authorization intent without a terminal event. That conservative policy avoided possible one-time approval reuse, but it left a safe pre-consumption interruption unnecessarily unrecoverable.

The underlying issue was a persistence-boundary mismatch: the authorization intent was committed in one SQLite transaction, approval consumption occurred in memory, and the transition outcome was committed in a later transaction.

## Implementation

### ResearchEventStore

Added `append_events(session_id, events)`. It validates the complete batch and its contiguous sequence/hash-chain links before writing. A single `BEGIN IMMEDIATE` transaction inserts every event and advances the session head once. Any validation or SQLite failure rolls back the whole batch. Existing `append_event` delegates to the batch API for a one-event batch.

### TECT lifecycle

The lifecycle now builds the authorization intent without persisting it immediately. It consumes the approval and constructs the terminal event, then appends the intent and terminal event together:

- Success: `TECT_X_TRANSITION_AUTHORIZATION_REQUESTED` + `TECT_X_TRANSITION_RECORDED`.
- Denial: `TECT_X_TRANSITION_AUTHORIZATION_REQUESTED` + `TECT_X_TRANSITION_AUTHORIZATION_FAILED`.

A failure before the batch commit leaves no durable intent. A successful batch leaves both events. A crash cannot expose only the new intent from this execution.

Existing unresolved intent-only records remain ambiguous and are not automatically resumed. This preserves the Module 14.6 safety boundary for historical records.

## Verification contract

- A malformed second event prevents the first event from being committed.
- An injected batch-commit failure leaves no authorization intent or transition event; the wrapper may append its independent rejection record.
- An interruption before consumption leaves no durable intent and the same still-issued approval can be retried.
- A successful transition stores the intent and terminal transition as adjacent events.
- Existing event-chain, replay, approval, expiry, revocation, and catalog tests must remain passing.

## Limitations

- SQLite atomicity applies only when both events are written through the same ResearchEventStore database and transaction.
- ApprovalRegistry remains an in-memory ledger whose durable state is represented by signed snapshots in the event history.
- A process crash after in-memory consumption but before SQLite commit loses that in-memory mutation; because neither intent nor transition is committed, recovery sees the prior durable approval state.
- This does not authenticate real-world approver identity beyond the configured host authorizer, establish scientific truth, or authorize evidence promotion.


## Exact-head verification record

- Pull request: [#1049](https://github.com/tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture/pull/1049)
- Implementation branch: `feat/module-14-7-atomic-tect-authorization`
- Exact PR head verified: `104cae1af60670e76b933dcdcb1ced02cdea21a6`
- Merge commit reported by GitHub: `aa5ec9e86c02c39a4de746084380a4a7f593bddf`
- Hosted pull-request workflows: **15 completed successfully; 0 failed**.
- Focused checks included the durable TECT lifecycle, durable event store, Universal Eventuality Registry contract and Rust assurance, and eventuality catalog validation. The remaining PR workflows also completed successfully.

This record documents hosted CI at the exact PR head. It is not a separate clean-checkout reproduction, a formal refinement proof, or evidence of scientific truth. The SQLite transaction boundary and host-managed approval identity trust boundary described above remain unchanged.
