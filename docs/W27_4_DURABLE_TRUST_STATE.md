# W27.4 — Durable trust-state and anti-rollback enforcement

## Purpose

W27.3 verifies signed policy history but requires callers to persist and pin the accepted head. W27.4 supplies transactional local persistence and an explicit independently retained anti-rollback pin.

## API

- `accept_signed_policy_snapshot(...)`: verifies the next signed snapshot against the caller's pinned sequence/digest and atomically advances a SQLite trust head.
- `read_trust_head(...)`: reads the locally persisted head for a configured root.
- `verify_trust_store_matches_pin(...)`: detects local state deletion, replacement or rollback relative to an external pin.

The external pin is the pair `(sequence, snapshot_sha256)`. Initialize with `(0, None)`; after acceptance, retain `next_external_pin` in a separately protected system and supply it on the next acceptance. If the external anchor is not updated, later acceptance intentionally fails closed.

## Transaction and failure behavior

SQLite uses an immediate write transaction, busy timeout, WAL and FULL synchronous mode. The store is namespaced by SHA-256 fingerprint of the configured Ed25519 root public key. It accepts only the exact next sequence and predecessor digest. Signature, expiry, digest, local-head and external-pin failures abort the transaction.

## Security limits

SQLite persistence survives ordinary process restarts but is not intrinsically rollback-proof. An attacker able to restore both the database and the external pin can still roll back state. The external pin must be protected independently (for example, an independently administered append-only service or hardware-backed monotonic counter). This increment does not implement that external service, distributed consensus, root-key identity, trusted time, host attestation, sandboxing, independent reproduction or scientific truth.
