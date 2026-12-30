# FI-018 — Approval receipt key rotation and revocation

## Scope

FI-018 adds host-supplied multi-key verification to `DurableApprovalConsumptionGuard`. A process may sign new receipts with one active key while verifying receipts created under explicitly supplied prior key IDs. Key material remains external to the database and repository.

## Rotation

Configure `receipt_signing_key` and `receipt_key_id` for the new active signer, and provide prior keys through `receipt_verification_keys`. A successful lookup reports the receipt's actual key ID. The guard never guesses a key from MAC contents and never falls back to legacy unsigned verification.

Example:

```python
guard = DurableApprovalConsumptionGuard(
    database_path,
    receipt_signing_key=new_key,
    receipt_key_id="approval-key-2027-02",
    receipt_verification_keys={"approval-key-2027-01": old_key},
)
```

The host must distribute a consistent keyring to all cooperating readers before switching writers. This implementation does not migrate or re-sign existing rows.

## Revocation

Pass revoked identifiers through `revoked_receipt_key_ids`. A receipt signed by a revoked key produces the explicit `REVOKED_KEY` verification outcome with no receipt payload. A revoked active signing key is rejected at construction. Unknown key IDs and mismatched MACs fail closed with a database verification error.

Revocation policy is supplied at process construction; it is not itself persisted, signed, remotely distributed, or protected against a compromised host. A caller must treat `REVOKED_KEY` as quarantine and must not retry or promote evidence.

## Pending transitions and assurance boundary

A pending TECT authorization intent remains unresolved if its consumption outcome cannot be authenticated. Key rotation does not authorize replay or consumption retry. Operators must preserve the intent, verify the configured keyring and revocation policy, and use independent manual reconciliation before any new approval is considered.

These tests exercise deterministic local SQLite behavior. They do not prove secret-manager integration, cross-host policy synchronization, atomic key revocation, secure key custody, anti-rollback protection, or production failover.
