# W27.20 — Evidence artifact content verification

## Purpose

W27.19 verifies Ed25519 signatures over evidence-reference descriptions. W27.20
adds a deterministic byte-level verification gate: every accepted signed
reference must resolve in a caller-supplied mapping, and the supplied bytes
must hash to the SHA-256 digest bound by the signature.

## Interface and behavior

`verify_witness_evidence_artifacts` accepts the W27.19 witness records and an
explicit mapping from evidence reference strings to byte strings. It first
runs W27.19 signature and coverage validation, then hashes the bytes for every
accepted signed attestation. Missing references and digest mismatches fail
closed. Invalidly signed records cannot become content-verified merely because
matching bytes were supplied.

The module intentionally performs no network requests, filesystem reads,
URL fetching, or implicit artifact resolution. The caller must obtain bytes
through its separately governed acquisition process and pass them explicitly.
The verifier reports per-witness/per-dimension outcomes and aggregate counts.

## Security interpretation

A passing result establishes that the supplied bytes match the SHA-256 digests
signed in accepted W27.19 attestations. It does not establish where those bytes
came from, whether the source is authentic or authoritative, whether the
reviewer is who they claim to be, whether the evidence supports the underlying
claim, or whether operational domains are genuinely independent. Hash equality
is integrity checking relative to a signed digest, not provenance or truth.

## Validation

Tests cover complete artifact coverage, missing artifacts, digest tampering,
invalid signatures, rejection of path/string substitutes for bytes, and
forwarding of custom coverage thresholds.

## Limitations and next gate

No network or local filesystem access is performed. The next gate is a
separately reviewed, allow-listed artifact acquisition adapter with provenance
metadata, size limits, and explicit trust policy. That adapter must not weaken
the deterministic byte-verification contract.
