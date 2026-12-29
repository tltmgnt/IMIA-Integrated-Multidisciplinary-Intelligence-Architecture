# Durable Approval Receipt Authentication

## Purpose

`DurableApprovalConsumptionGuard` can authenticate each durable consumption receipt with HMAC-SHA-256. This supplements SQLite's structural `PRAGMA integrity_check` with keyed integrity: a storage operator who can edit receipt columns but does not possess the configured key cannot silently change the approval ID, request digest, consumer, timestamp, or key identity.

## Configuration

Provision a stable secret of at least 32 bytes through the host's secret manager or protected runtime configuration. Pass the same secret and explicit key identifier to every process that reads or writes the database:

```python
guard = DurableApprovalConsumptionGuard(
    database_path,
    receipt_signing_key=receipt_key,  # load from a secret manager; never commit it
    receipt_key_id="approval-receipt-2026-01",
)
```

The implementation does not generate, persist, print, or recover this secret. A process restart must receive the same key and key ID. A missing key, wrong key, wrong key ID, malformed MAC, or unsigned legacy receipt in authenticated mode fails closed with a database error. Do not catch that error and reinterpret it as an absent receipt.

## Storage migration and compatibility

The guard adds three columns to existing `consumed_approvals` tables: `receipt_version`, `receipt_key_id`, and `receipt_mac`. Existing rows are retained as version 0 and remain readable only in legacy mode (no receipt key configured). New rows are version 1 when a key is configured. Authenticated mode deliberately rejects version-0 rows; operators must explicitly decide how to handle legacy records rather than silently treating them as authenticated.

`lookup()` is a raw diagnostic read and does not authenticate. Security-sensitive code must use `verified_lookup()`.

## Key lifecycle

- Keep the key outside the database and repository; restrict read access and maintain protected backups.
- All cooperating processes must use the same active key and key ID.
- This initial version supports one active verification key per guard instance. It does not implement overlapping-key rotation or automatic re-signing. Rotation requires a separately designed migration with old-key verification and explicit re-authentication.
- Losing the key makes authenticated receipts unverifiable. Do not silently fall back to unsigned mode.

## Security boundaries

HMAC authenticates receipt contents against unauthorized edits by an actor who lacks the key. It does **not** prove that the receipt is the newest state, prevent deletion of a receipt, detect rollback to an older valid database snapshot, protect against an attacker who also obtains the key, or provide an independently witnessed audit trail. SQLite integrity checks likewise do not provide those guarantees. External append-only anchoring and anti-rollback state are separate future work.

## Verification status

The implementation adds regression tests for successful authenticated restart, field tampering, wrong key, wrong key ID, downgrade rejection, legacy-schema migration, and minimum key length. These tests must pass in CI before this capability is considered verified. No production key-management integration is claimed.
