# Milestone 161 — Authenticated Independent Verification

## Purpose

Add a trust-policy layer around statement-bound independent mathematical
reviews and reproduction attestations. The layer verifies HMAC signatures,
key scope, revocation status, and identity/organization/runner bindings before
passing the evidence into the existing exact-binding review/reproduction audit.

## Trust model

- A configured key authenticates possession of a shared secret.
- A review key is bound to a configured reviewer subject and organization label.
- A reproduction key is bound to a configured runner identity.
- Keys have explicit scopes and may be revoked by changing the trust policy.
- Review and reproduction signatures cover canonical serialized payloads,
  including exact statement, candidate, benchmark and evidence bindings.
- Duplicate review IDs and reproduction run IDs are rejected.

## Important limitations

HMAC does **not** prove a natural person's identity, organizational affiliation,
reviewer expertise, independence, or mathematical correctness. It does not
prevent collusion among key holders. Shared secrets require secure provisioning
and rotation outside this module. Runner/environment independence remains
subject to the upstream reproduction model and supplied fingerprints. No Lean
process is launched and no execution host is independently measured here.

A production deployment should use managed asymmetric signing keys, identity
proofing, key custody controls, revocation distribution, and independently
operated execution infrastructure. This module deliberately does not claim
those controls exist.

## Use

Configure `VerificationTrustPolicy` with principals and scopes. Use
`sign_review` and `sign_reproduction` at the evidence-producing boundary.
Pass only signed envelopes to `assess_authenticated_independent_verification`.
The returned report contains the underlying exact-binding assessment and a
deterministic digest of the authenticated evidence summary.

All outputs preserve `proof_validity=NOT_VERIFIED` and
`claim_state_mutated=false`.
