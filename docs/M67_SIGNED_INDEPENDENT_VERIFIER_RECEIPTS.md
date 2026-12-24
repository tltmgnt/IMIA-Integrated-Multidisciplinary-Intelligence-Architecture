# M67 — Authenticated Independent-Verifier Receipts

## Objective

Prevent a self-asserted separate-authoring flag and distinct implementation
labels from being mistaken for authenticated independent verification.

## Implementation

The new src/imia/signed_verification.py module adds Ed25519-signed receipts.
The verifier signs the canonical JSON record with a private key held outside
the repository. Validation requires a separately supplied trusted-key registry
that binds a key ID to the verifier identity. The candidate's record cannot
introduce its own trusted key.

Tests cover successful signature verification, payload tampering, untrusted
keys, registry identity mismatch, and candidate/verifier identity collision.

## Assurance boundaries

- A valid signature authenticates the receipt to an enrolled key; it does not
  prove that the key holder is independent, qualified, or honest.
- Trusted-key enrollment and revocation require an external governance process.
- The reference runner must be separately authored and executed; a signature
  cannot make a copied implementation independent.
- Matching output digests establish agreement only for the frozen bounded input.
- No signed receipt promotes a theorem or proves a Millennium Problem.

## Operational requirements

1. Enroll verifier public keys through an independently governed process.
2. Keep private keys with the verifier; never commit them or place them in
   campaign artifacts.
3. Freeze and hash inputs before independent execution.
4. Sign the complete record after execution and comparison.
5. Verify against an externally supplied trust registry.
6. Retain key enrollment/revocation evidence and reviewer disposition.
7. Keep theorem-level assurance blocked until domain-specific proof and expert
   review gates pass.

The trust registry is intentionally not populated by this change. No verifier
identity is presumed trusted.
