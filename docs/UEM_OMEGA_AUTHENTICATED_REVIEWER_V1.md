# UEM-Ω authenticated reviewer authorization v1

## Purpose

This increment adds Ed25519 verification for semantic-review records against
the repository's trusted reviewer-key registry at
`research/paper1/review/trusted-reviewer-keys.json`. The signed bytes are a
domain separator followed by deterministic compact JSON for the complete
semantic review record, including the record digest.

## Verification contract

- Require a valid, untampered semantic review record.
- Require a 64-character lowercase SHA-256 key ID and 128-character lowercase
  Ed25519 signature hex.
- Resolve exactly one enrolled key from the trusted registry.
- Require key status `ACTIVE`, exact reviewer-name match, a 32-byte public key,
  and a key ID equal to SHA-256 of the raw public key.
- Verify Ed25519 over
  `IMIA-UEM-OMEGA-SEMANTIC-REVIEW-V1\0` plus canonical review JSON.
- Reject unknown, duplicate, revoked, malformed, mismatched, or invalid keys
  and signatures. An empty registry rejects all signatures.

## Tests and trust boundary

Tests generate ephemeral keys and a temporary registry. Those test keys are
not enrolled in the repository registry and are not trusted outside tests.
The production registry remains empty until a real reviewer completes
independent identity, expertise, independence, conflict, and proof-of-possession
vetting through the existing enrollment process.

A valid signature proves control of the corresponding enrolled private key
and integrity of the signed review payload. It does not independently prove
real-world identity, expertise, independence, absence of conflicts, trusted
time, correctness of the review, or mathematical truth. Registry changes
remain trust-root changes and require protected, independently reviewed
governance.

The verifier uses the optional `cryptography` dependency. It does not add
private-key generation, signing, key enrollment, key rotation, or key revocation
automation. It does not convert the semantic review record into a canonical
catalog mutation or TECT-X acceptance.
