# TGA-Ω M2.6 — Version-Bound Integrity Attestation

## Scope

M2.6 adds an unsigned integrity sidecar for a validated TGA state envelope. It binds the canonical state digest, source-snapshot SHA-256, state identity and revision, target schema, adapter identifier, and adapter version.

## Status semantics

- `CONTENT_BOUND_UNAUTHENTICATED`: envelope content and declared version context match the sidecar.
- `INVALID`: malformed sidecar, digest mismatch, or state binding mismatch.
- `STALE`: content bindings match, but the recorded adapter version differs from the expected current version; revalidation is required.

## Assurance boundary

This is not a digital signature, authenticated identity, trusted timestamp, certificate, or externally anchored provenance record. Anyone able to replace both an envelope and its sidecar can recompute the hashes. Do not promote this result to authenticated evidence or use it as an authorization credential.

The sidecar is separate from the state envelope so the existing state schema remains stable. Historical sidecars should be retained as separate artifacts; new verification results supersede but do not overwrite earlier records.

## Revalidation triggers

Revalidate when envelope content or revision changes, target schema changes, adapter identifier/version changes, or source snapshot digest changes. A stale attestation is not current verification.

## Next assurance gap

Trusted provenance remains unimplemented. It requires a separately governed trust root, key enrollment/revocation, signature algorithm and canonical signed payload, trusted time/anchoring policy, and integration with the existing evidence/reproduction governance authority. This module deliberately does not invent a parallel authority.
