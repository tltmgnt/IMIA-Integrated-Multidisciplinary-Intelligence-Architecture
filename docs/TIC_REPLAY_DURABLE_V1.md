# Durable TIC replay audit and backend attestation v1

Schemas:
- `imia.tic-replay-durable-ledger.v1`
- `imia.tic-backend-attestation.v1`

## Durable audit ledger

`SQLiteTICReplayAuditLedger` stores replay records in SQLite with a unique
replay ID, transactionally computed predecessor digest, canonical record JSON,
and entry digest. Appends use `BEGIN IMMEDIATE`; the database uses WAL and
FULL synchronous mode. Reopening the ledger preserves records. Verification
recomputes the chain. A checkpoint contains the record count and head digest;
callers must retain it independently and supply it later to detect rollback
or truncation relative to that checkpoint.

The checkpoint is not intrinsically trusted. If an attacker can rewrite both
the database and the independently retained checkpoint, this mechanism cannot
detect that coordinated change. SQLite file permissions, backups, replication,
key custody, host security and checkpoint storage remain deployment concerns.

## Backend attestation

A `BackendAttestation` binds a backend ID and descriptor digest to a trust-root
ID, algorithm label and validity window. Verification requires:
1. An explicitly configured trust-root object.
2. An injected signature-verifier callback that validates the canonical payload
   bytes and signature using that root and rejects unsupported algorithms.
3. A descriptor digest match and a currently valid time window.

The module deliberately does not pretend that an algorithm label or a digest
authenticates an environment. Cryptographic correctness depends on the supplied
verifier and trust-root provisioning. Key rotation, revocation, certificate
chains, trusted timestamps and hardware/runtime attestation are not implemented.

## Assurance limits

Durable SQLite storage is not a tamper-proof log. The hash chain is useful for
integrity checking, and independently retained checkpoints can detect rollback
relative to a trusted checkpoint. Backend attestation is accepted only when the
provided verifier returns true for a configured trust root. A verified descriptor
still does not prove that the runner actually executed the attested binary or
container. Replay remains computational evidence, not scientific truth or
independent experimental replication.
