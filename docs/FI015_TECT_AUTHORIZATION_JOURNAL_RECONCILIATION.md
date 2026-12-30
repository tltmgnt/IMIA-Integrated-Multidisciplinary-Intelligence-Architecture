# FI-015 — TECT authorization journal reconciliation

## Scope

This increment extends the authoritative, read-only cross-store reconciliation path to inspect the ResearchEventStore authorization intent and terminal records alongside the durable approval-consumption receipt.

## Reconciled cases

- No journal records and no consumption receipt: no durable observation; this is not permission to retry.
- One intent without a terminal: block for manual reconciliation, regardless of whether a receipt is currently visible.
- Duplicate intents, duplicate terminals, or transition/failure contradictions: quarantine read-only.
- Terminal without an intent: quarantine as an orphan terminal.
- Transition or failure whose supersedes field does not bind to the exact intent record ID: quarantine as stale or unmatched.
- Intent and terminal whose approval request digests differ: quarantine.
- A failed terminal alongside a durable consumption receipt: quarantine.
- Exactly one matching intent, transition and consumption receipt with matching request digest: classify as consistent.

## Integrity and mutation boundary

The guard is read through its integrity-checked authoritative lookup, and the event journal is read through ResearchEventStore hash-chain/head validation. Read failures propagate; they are never treated as missing records. This code does not repair either store, authorize retry, restore approval state, promote evidence, or establish scientific truth.

## Limitations

The tests use deterministic SQLite fixtures and constructed journal records. They do not simulate physical power loss, distributed partitions, malicious host compromise, or all possible storage-controller failure modes. The reconciliation result is a conservative classification, not a proof that external authorization identities or scientific content are valid.
