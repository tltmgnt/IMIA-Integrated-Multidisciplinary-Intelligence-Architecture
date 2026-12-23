# M55 — Reproducible Research Artifacts & Independent Verification Attestation Ω

This milestone adds a local evidence gate, not an independent reproduction service.
It binds run records to a content-addressed manifest and checks consistency of
reported outputs. It does not authenticate identities or prove that runs occurred.

## Contract

`digest(bytes)` returns a SHA-256 hex digest. `manifest_id(manifest)` hashes
canonical JSON (sorted keys, compact separators, UTF-8); use JSON objects with
string keys and JSON-compatible values. The manifest requires nonempty strings
for claim, scope, input_digest and expected_output_digest. Callers should compute
digests from actual artifact bytes and retain those bytes in durable storage.
The gate does not retrieve or verify the referenced bytes.

A Run records manifest ID, verifier identity, version, operator, environment,
result and output digest. Supply the full set of records and a revocation list
to `assess`. The caller is responsible for authenticating records and for
maintaining a complete revocation list.

## Decisions

- PENDING: insufficient distinct operator/verifier pairs.
- BLOCKED: malformed records, mismatched manifests, failed runs or conflicting output.
- REVOKED: a manifest, input or output identifier is revoked.
- CANDIDATE_REPRODUCTION: records agree and include distinct operator and
  verifier identities. This is not authenticated independent reproduction.

The gate is deliberately conservative: any supplied failed or conflicting run
blocks the candidate. Re-evaluate after revocation; decisions are not persistent.

## Trust boundary

Distinct strings do not establish independent operators or implementations.
A production system needs authenticated execution attestations, trusted identity
and independence policy, artifact storage, a durable append-only ledger,
revocation distribution and authorized review. No claim is automatically
promoted to ASSURED. A checked propositional certificate is not a proof of an
unrelated general theorem.

## Validation

Run `python -m pytest tests/test_m55_attestation.py` and the repository CI.
Tests cover candidate agreement, missing diversity, mismatches, failures,
revocation and malformed input. CI and independent reproduction must be
confirmed separately.
