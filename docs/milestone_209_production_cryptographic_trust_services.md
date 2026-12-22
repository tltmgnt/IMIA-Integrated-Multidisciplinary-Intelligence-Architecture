# IMIA Milestone 209 — Production Cryptographic Verification and Durable Trust Infrastructure

## Objective

Replace demonstration trust callbacks with deployable cryptographic verification and durable replay/event services. This milestone supplies local SQLite-backed persistence and an Ed25519 verifier adapter; it does not claim that a production institutional trust deployment is complete.

## Components

- **Ed25519SignatureVerifier:** loads PEM Ed25519 public keys, verifies base64 signatures over the exact canonical message bytes, and optionally checks SHA-256 of DER SubjectPublicKeyInfo against the registered digest.
- **SQLiteRegistryEventStore:** append-only event storage with WAL, FULL synchronous mode, unique event/sequence constraints, atomic compare-and-append under an immediate transaction, persistent head, pagination, and chain verification.
- **SQLiteNonceStore:** durable, atomic one-time nonce consumption with a unique authority/nonce key. Nonces are not automatically expired or deleted.
- **TrustServiceBundle:** exposes signature and nonce methods compatible with injected verifier/consumer callables.
- **public_key_sha256:** computes the registry-compatible digest for public-key registration.

## Security boundaries

SQLite is a local deployment option, not a distributed database or high-availability service. Database file permissions, encrypted storage, backup integrity, filesystem durability, OS isolation, and externally protected chain-head checkpoints remain operator responsibilities. A local database administrator can rewrite the database and recompute the hash chain. Deployments needing multi-host concurrency should use an appropriately configured transactional database and equivalent uniqueness/locking constraints.

The verifier uses the optional `cryptography` dependency and Ed25519 only. Private keys are never loaded or managed here. Public-key registration and institutional identity proofing remain upstream responsibilities. The verifier must be given public keys from a trusted, independently authenticated registry snapshot.

## Integration

Use `TrustServiceBundle.verify_signature` and `TrustServiceBundle.consume_nonce` as the verifier and nonce-consumer callbacks accepted by Milestones 207/208. Signature input is the exact canonical UTF-8 byte sequence. The nonce store key is authority ID plus nonce.

## Proof-state invariants

Trust-service success means only that a registered key verified a signed workflow authorization and the nonce was unused. It does not establish theorem truth, mathematical correctness, or solve any Millennium Problem. Proof validity remains `NOT_VERIFIED`; theorem resolution remains `NOT_ASSESSED`; claim state is not mutated.

## Tests

Twenty synthetic tests cover persistent event storage, event-chain integrity, atomic head conflicts, nonce replay and persistence, key-verifier failure behavior, and proof-state invariants. Tests are authored but must be run in the repository CI before acceptance.
