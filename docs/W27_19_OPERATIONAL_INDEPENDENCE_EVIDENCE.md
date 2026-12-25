# W27.19 — Signed operational-independence evidence coverage

## Purpose

W27.18 counts distinct receipt-signing keys. W27.19 adds a separate,
read-only assessment of signed evidence descriptions for operational
separation across ownership, administration, hosting, key custody, and
retention.

## Contract

Each witness profile declares a witness ID and claimed operational domain.
For each required dimension, it supplies an evidence reference, SHA-256
digest, reviewer ID/domain, Ed25519 public key, and signature. The signature
covers the canonical W27.19 payload binding all of those fields to the witness
and its claimed operational domain.

The assessor verifies signatures, digest syntax, dimension coverage, and the
number of distinct claimed operational domains. Missing or invalid records
do not count. Duplicate witness IDs fail closed.

## Security interpretation

A successful result means only that configured reviewer keys signed
well-formed evidence references for all required dimensions and that the
complete witness profiles declare the configured number of distinct
operational-domain labels.

It does **not** fetch or hash the referenced artifacts, authenticate reviewer
identities, validate organizational ownership, prove infrastructure separation,
prove independent key custody, establish trusted time, or prove that claimed
domains are genuinely independent. Signature verification establishes
integrity under supplied public keys, not the identity or honesty of their
owners. These claims require out-of-band identity, provider, governance, and
operational audits.

## Validation

Tests cover complete coverage, missing dimensions, payload tampering,
duplicate witness IDs, same-domain insufficiency, invalid digests/signatures,
threshold validation, and custom required dimensions.

## Limits

The module is read-only. It does not contact witness services, alter W27.18
quorum decisions, or establish scientific truth.
