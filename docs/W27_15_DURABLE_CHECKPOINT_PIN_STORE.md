# W27.15 — Durable checkpoint pin store

## Purpose

W27.14 verifies a signed tree-head extension but deliberately does not mutate
caller state. W27.15 adds a local transactional pin store so accepted checkpoint
advancement is persisted atomically and stale writers cannot silently overwrite
newer pins.

## Contract

- Trust domains are namespaced by log ID and SHA-256 fingerprint of the pinned
  Ed25519 authority public key.
- Initial pin creation verifies a signed tree head and is insert-only. The
  initial head must be authenticated out of band by the operator.
- Advancement composes W27.14 signature, predecessor-link, minimum-size and
  Merkle consistency verification with a SQLite `BEGIN IMMEDIATE` transaction.
- The caller supplies the expected prior digest. The transaction checks both
  digest and tree size before updating; a stale or concurrent writer fails
  closed with a compare-and-swap conflict.
- Local state can be checked against an independently retained digest/size pin.
- SQLite uses WAL mode, a busy timeout and `synchronous=FULL`; successful
  commit is local transactional durability, not hardware-backed immutability.

## API

- `initialize_checkpoint_pin(...)`: verify and insert the authenticated initial
  signed head; refuses to overwrite an existing trust domain.
- `read_checkpoint_pin(...)`: retrieve the current local pin.
- `advance_checkpoint_pin(...)`: verify an append-only extension and atomically
  advance the local pin against the caller's expected prior digest.
- `verify_checkpoint_pin_matches_external(...)`: detect local deletion,
  replacement or rollback relative to a separately retained pin.

## Validation

Tests cover initialization, valid extension, insert-only behavior, wrong log,
stale digest, replay, trust-domain separation, malformed pins, and database
deletion detected by an external pin.

## Limits

The SQLite database is not intrinsically rollback-proof. The independent pin
must be stored outside this database under separate administrative control.
A successful local transaction does not authenticate the operator, establish
trusted time, prove public-log availability or event completeness, prevent a
signing authority from equivocating, or establish scientific truth. Filesystem,
SQLite, storage-controller and host crash guarantees depend on deployment
platform and configuration. A separate crash/recovery drill remains necessary.
