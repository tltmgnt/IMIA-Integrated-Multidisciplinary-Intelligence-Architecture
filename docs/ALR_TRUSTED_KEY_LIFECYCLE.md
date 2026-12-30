# ALR-03 — Trusted signer policy and lifecycle

## Implemented in this increment

`src/imia/alr_trusted_key_policy.py` provides a signed, versioned policy snapshot for ALR evidence signers.

- Enrollment entries contain an Ed25519 proof-of-possession over a domain-separated, canonical enrollment statement. Proof of possession is not admission: only the independently pinned policy authority signature admits the key.
- Each key has an immutable ID, public-key fingerprint, explicit scopes, validity interval, and lifecycle state.
- Policy snapshots carry a generation, predecessor digest, canonical digest, and authority signature. Verifiers can require a minimum generation and exact predecessor digest.
- Retirement and revocation are successor-snapshot transitions. Key IDs are not reused; rotation means retiring/revoking the old entry and admitting a new ID in the successor snapshot.
- Role/scope authorization is evaluated separately from detached signature validity.
- Historical checks can evaluate a retired/revoked key only when the supplied verification time is before its lifecycle boundary. The caller-supplied time is not a trusted timestamp.
- The detached digest verifier checks the Ed25519 signature over the ASCII hexadecimal ALR content digest, matching the ALR signing contract.

## Trust boundaries and non-goals

The caller must independently pin the authority public key. A policy signature proves integrity relative to that pinned key; it does not prove the authority's real-world identity, organizational independence, key custody, or trusted time. `minimum_generation` and `expected_previous_digest` must be compared with a high-water mark protected outside attacker-writable policy storage. This module does not provide a rollback-proof external anchor, dual-control approval, emergency recovery ceremony, or trusted timestamping.

The module is not yet wired into `verify_and_record_alr_signed_evidence`. Therefore ALR-02 audit events do not yet automatically bind this policy snapshot. That adapter integration is a required follow-on before ALR-03 can be considered complete. No signer identity, scientific truth, physical measurement, novelty, or reproducibility is inferred.

## Verification

`tests/test_alr_trusted_key_policy.py` covers policy signature and proof of possession, role denial, policy tampering, predecessor pinning, retirement, revocation, rotation, detached signature verification, and invalid lifecycle transitions. Tests have been authored; exact-head CI and independent clean-checkout reproduction are pending.
