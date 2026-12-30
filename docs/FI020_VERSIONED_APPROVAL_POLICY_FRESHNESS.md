# FI-020 — Versioned approval-policy freshness

## Purpose

FI-020 lets a host require an exact approval-policy snapshot version before receipt reconciliation. The guard's configured `receipt_policy_version` identifies the policy snapshot loaded by that process; the caller supplies the independently obtained `required_policy_version` for the operation.

When a caller requires a version, missing, older, or newer snapshot versions fail closed before the event journal is read. No receipt payload is returned for these outcomes, and reconciliation quarantines without retry, mutation, or evidence promotion.

## Outcomes

- `POLICY_VERSION_UNAVAILABLE`: the guard has no versioned policy snapshot.
- `STALE_POLICY_SNAPSHOT`: the loaded snapshot version is below the host-required version.
- `POLICY_VERSION_MISMATCH`: the loaded snapshot version is above the required version; it is not silently treated as equivalent.
- Reconciliation maps these to `AUTHORITATIVE_POLICY_VERSION_UNAVAILABLE`, `AUTHORITATIVE_POLICY_SNAPSHOT_STALE`, or `AUTHORITATIVE_POLICY_VERSION_MISMATCH`, with `snapshot_assurance=AUTHORITATIVE_POLICY_NOT_VERIFIED`.

Versions are non-negative integers; booleans are rejected. A required version is optional for backward compatibility. A caller that needs freshness enforcement MUST pass `required_policy_version` to both `DurableApprovalConsumptionGuard.consume` and `reconcile_authoritative_approval`; omitting it preserves the earlier FI-018 process-local behavior and makes no freshness claim. Consumption raises `ApprovalPolicyVersionError` with a stable status (`POLICY_VERSION_UNAVAILABLE`, `STALE_POLICY_SNAPSHOT`, or `POLICY_VERSION_MISMATCH`) before opening the database when the required version is not exact.

## Host integration contract

The expected version must come from a host-controlled authoritative policy source independent of the guard instance being checked. The guard's `receipt_policy_version` must be set to the version of the key/revocation snapshot actually loaded. Deployments should advance the authoritative version whenever relevant signing-key or revocation policy changes, and should distribute a complete snapshot before using that version.

This code compares version labels; it does not fetch, authenticate, sign, persist, distribute, or protect the policy source. It does not prove that a host supplied the truthful version, that all key material corresponds to the declared version, or that the expected version itself is current. Anti-rollback requires an independently authenticated monotonic host policy authority and is not claimed here.

## Recovery and assurance boundary

Unavailable, stale, and mismatched snapshots produce read-only quarantine. The implementation does not refresh policy, retry reads, rotate keys, or replay transitions. The operator must restore and independently validate the authoritative host policy, then initiate a new reconciliation with a newly obtained required version.

Tests cover exact, missing, stale, newer/mismatched versions and prove that a stale policy blocks event-store reads. They do not establish cross-host synchronization, secure key custody, signed policy provenance, monotonic anti-rollback, clock trust, or production readiness.
