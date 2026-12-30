# FI-022 — Signed approval-receipt policy snapshots

## Contract

FI-022 adds an approval-specific Ed25519 policy envelope. The signed payload binds a policy ID, monotonically increasing sequence, explicit validity interval, active receipt key ID, allowed receipt key IDs, revoked receipt key IDs, and predecessor snapshot digest. A verified immutable policy object can be supplied to `DurableApprovalConsumptionGuard`; the guard checks its active key and keyring against the signed allowlist/revocation set and derives its policy version from the verified sequence.

## Anti-rollback

The verifier requires the caller to provide both a minimum sequence and the expected predecessor digest. The caller must retain these values independently and advance them only after accepting the exact next snapshot. The verifier does not persist an anchor, provide trusted time, authenticate the real-world root owner, or synchronize hosts. A local sequence number or signature alone is not proof against rollback.

## Key separation

The Ed25519 root signing key is distinct from HMAC receipt keys. The root private key must remain outside the repository and application database. Receipt HMAC key bytes remain host-managed. The signed policy binds key identifiers and lifecycle status, not secret key material.

## Assurance boundary

Tests establish signature/digest binding, validity checks against caller-supplied time, exact sequence/predecessor checks, and keyring compatibility. They do not establish root-owner identity, trusted time, secure key custody, independent pin storage, cross-host atomicity, or production readiness. Rejected policy must not authorize consumption or evidence promotion.
