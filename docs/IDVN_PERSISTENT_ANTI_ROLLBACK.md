# IDVN persistent anti-rollback policy governance

## Design

This increment reuses W27.3 signed policy snapshots and their existing hash-linked history verifier. It adds a SQLite-backed local policy head keyed by the fingerprint of the caller-pinned Ed25519 root key.

Acceptance is serialized with `BEGIN IMMEDIATE`, uses WAL plus FULL synchronous mode, verifies the complete oldest-to-newest signed history, requires exactly one successor to the independently retained sequence/digest, and commits the new local head atomically.

## External anchor is mandatory

The database is not its own anti-rollback anchor. The host must retain the returned `next_external_pin` in a separately protected store (for example a host-controlled KMS-backed record, hardware monotonic counter, or independently witnessed registry) and supply it on every later acceptance. A missing, stale, rolled-back, or mismatched local database fails closed against that pin.

If the local database commit succeeds but the external pin update is interrupted, `reconcile_external_pin` may report a one-step anchor lag after revalidating the complete signed history. It never changes the external anchor itself; host reconciliation is explicit.

## API

- `accept_idvn_policy_successor(...)`
- `read_idvn_policy_head(...)`
- `verify_idvn_policy_head_pin(...)`
- `reconcile_external_pin(...)`

## Assurance boundaries

This is durable local state plus an external-pin protocol, not hardware rollback resistance, distributed consensus, authenticated root-owner identity, trusted time, or a KMS integration. A root signature authenticates policy bytes relative to the caller-pinned key. A valid policy receipt does not prove verifier execution or scientific truth.
