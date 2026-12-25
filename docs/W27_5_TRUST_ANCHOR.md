# W27.5 — Independent Append-Only Trust-Anchor Adapter

## Purpose and contract

W27.4 stores accepted policy heads locally and requires an independent pin. This increment adds a reference adapter for a separately administered trust-anchor service. Ed25519 administrator authorization binds a request ID, trust-root fingerprint, expected sequence/digest, and exact next sequence/digest. The service authenticates the request, performs compare-and-swap (CAS) in a serialized transaction, appends an event, and returns a signed receipt.

Identical retries are idempotent. Reusing a request ID for different content, stale heads, forks, malformed digests, invalid signatures, and non-consecutive sequences fail closed. Append-only SQL triggers reject ordinary UPDATE/DELETE operations. Signed receipts link to the preceding receipt digest and can be converted to the W27.4 pin shape after verification.

## Recovery and reconciliation

1. Verify the external receipt and, where available, the complete anchor history.
2. Read the external head and local W27.4 head.
3. If they match, proceed.
4. If the external anchor is exactly one sequence ahead, recover the corresponding signed W27.3 snapshot and follow a documented operator-approved reconciliation; never silently rewrite local state.
5. If either side is ahead by more than one, behind, or has a different digest, stop and require operator investigation.
6. Do not accept another policy update until the local and external heads agree.
7. Use the same request ID for a retry after an ambiguous network response; the service returns the original receipt.

The pin conversion helper returns only sequence and snapshot digest. It does not update W27.4 storage.

## Deployment/security boundaries

The SQLite adapter is a reference service, **not proof of an independently administered deployment**. Its database, backups, authorization key, receipt-signing key, and administrator must be controlled in a separate security/administrative domain from W27.4. Same-host/same-admin operation is not an independent anti-rollback anchor.

SQL triggers stop ordinary client mutations but do not stop an administrator from replacing the database, dropping triggers, or rewriting files. Deployments need externally retained immutable backups, monitoring, independent key custody, access control, and an authenticated transport. This code does not implement network transport, human identity authentication, key rotation, hardware-backed storage, trusted time, distributed consensus, or malicious-administrator resistance. Signatures prove use of configured keys, not organizational identity. No scientific truth or independent reproduction is established.

## Validation

Tests cover authorized CAS, signed receipt verification and W27.4 pin conversion, stale/fork rejection, idempotent retries, request-ID reuse, tampering, wrong keys, append-only triggers, history verification after reopen, concurrent genesis writes, malformed sequences, and filesystem-only storage.

## Progress block

- Output ID: W27.5
- Title: Independent append-only trust-anchor reference adapter
- Implementation: IMPLEMENTED (reference adapter and tests)
- Validation: PENDING exact-head CI
- Evidence: src/imia/w27_5_trust_anchor.py; tests/test_w27_5_trust_anchor.py; this document
- Results: No deployment independence or operational security result claimed.
- Limitations: SQLite reference backend; separate administration is a deployment requirement, not proven by code.
- Risks / blockers: Independent deployment, key custody, backup/restore, and operational reconciliation remain outstanding.
- Next action: Pass exact-head CI, then implement separately deployed authenticated service and recovery drill.
- Owner: IMIA maintainers
- Last updated: 2026-12-25
