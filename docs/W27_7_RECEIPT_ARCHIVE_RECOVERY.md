# W27.7 — Independently Retainable Trust-Anchor Receipt Archives

## Purpose

W27.7 provides a portable, content-addressed archive of the W27.5 service-signed receipt chain. The archive can be copied into a separately administered retention domain and independently verified later with the pinned service public key. It is an evidence-retention and recovery-comparison artifact; it does not restore or mutate the live anchor or W27.4 trust state.

## Archive contract

The versioned `imia.w27-7-receipt-archive.v1` document binds:
- trust-root fingerprint and service-key fingerprint;
- ordered signed receipts, including each request ID, request-payload digest, sequence transition, snapshot digest and predecessor receipt digest;
- receipt count and canonical archive SHA-256.

Creation and verification fail closed on invalid signatures, wrong roots, missing/reordered/replayed receipts, repeated request IDs, sequence gaps, predecessor digest mismatch, unexpected fields, and archive digest mismatch. JSON loading rejects duplicate keys. Reads are bounded to 16 MiB.

## Retention behavior

`write_receipt_archive` verifies before writing, creates the destination exclusively, refuses to overwrite an existing file, flushes and fsyncs the file. The caller must copy the artifact to storage in a genuinely separate administrative/security domain and retain the service public key through a trusted key-custody process. A local path, a second directory, a file hash, and a successful write do not prove independent retention, immutability, durable backup, or trusted time.

## Recovery comparison

`classify_receipt_recovery` compares a verified archive head with a caller-supplied local sequence/digest. It returns SYNCHRONIZED, ARCHIVE_AHEAD_ONE, LOCAL_AHEAD_ONE or DIVERGED. It never mutates either state. Any mismatch requires operator investigation and explicit approval; this module does not restore policy snapshots, write W27.4 pins, or retry a CAS request.

## Validation

Tests cover signed multi-event archive creation and verification, write/read round trip, overwrite refusal, duplicate JSON keys, archive and receipt tampering, wrong roots, omission, reordering, replay, duplicate request IDs, and recovery-state classification. These are software contract tests, not proof of a separately deployed retention service or successful operational disaster-recovery drill.

## Progress block

- Output ID: W27.7
- Title: Independently retainable trust-anchor receipt archives and recovery comparison
- Implementation: IMPLEMENTED (portable archive contract, bounded verifier, exclusive file writer, non-mutating recovery classifier)
- Validation: PENDING exact-head CI
- Evidence: `src/imia/w27_7_receipt_archive.py`; `tests/test_w27_7_receipt_archive.py`; this document
- Results: No independent storage, immutable retention, trusted time, or operational recovery outcome claimed.
- Limitations: Caller must arrange separate administration, backup, key custody and periodic restore verification.
- Risks / blockers: External retention domain and witnessed restore/recovery drill remain outstanding.
- Next action: Pass exact-head CI; then run a controlled external-retention and recovery drill.
- Owner: IMIA maintainers
- Last updated: 2026-12-25
