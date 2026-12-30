# FI-017 — Authenticated approval receipt reconciliation

## Root cause

The durable approval guard exposes an explicit `verify_lookup` result that distinguishes authenticated HMAC receipts from legacy integrity-only receipts. Its compatibility helper `verified_lookup` returns receipt fields for both. The earlier reconciliation adapter used that compatibility helper and therefore could classify a legacy, unauthenticated receipt as though it had been verified.

## Repair

The authoritative TECT reconciliation path now calls `verify_lookup` directly. It accepts only `AUTHENTICATED` receipts or `NOT_PRESENT`. A legacy `UNAUTHENTICATED` receipt is quarantined read-only; unsupported verification states also fail closed. The result records the verification method without exposing key material.

## Operational requirement

To reconcile a consumed approval as authenticated, the host must provision the same receipt-signing key and key ID used when the receipt was created. Missing or mismatched key material causes the guard's verifier to raise rather than silently downgrade. Existing unauthenticated legacy receipts remain readable through compatibility APIs but are not accepted as authenticated evidence by this reconciliation path.

## Assurance boundary

This is receipt authentication under the configured HMAC key, not proof of key custody, signer identity beyond host key configuration, protection against a compromised host, event-source authenticity, or scientific correctness. Reconciliation is read-only and does not authorize retry, evidence promotion, or automatic repair.
