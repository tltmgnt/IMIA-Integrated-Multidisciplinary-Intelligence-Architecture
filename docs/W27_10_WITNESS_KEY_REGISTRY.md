# W27.10 — Governed Witness-Key Registry and Revocation

## Objective

Introduce an authority-signed, generation-numbered witness registry. It binds witness IDs to Ed25519 public keys, authorized roles, administration domains, activation times, and revocation state. Recovery evidence is verified against the registry rather than an ad hoc caller-supplied key map.

## Registry contract

- Canonical schema: imia.w27-10-witness-key-registry.v1.
- Authority signature and fingerprint bind the complete registry snapshot.
- Each entry binds witness ID, role, administration domain, raw Ed25519 public key, key fingerprint, not-before time, and active/revoked state.
- Revocation records require a timezone-aware effective time and reason.
- Duplicate witness IDs and administration domains are rejected.
- Verifiers can enforce a minimum registry generation to reject stale snapshots.

## Evidence verification

verify_evidence_with_witness_registry verifies the registry first, resolves every bundle witness to a registered key, enforces role and administration-domain bindings, checks key activation time, and rejects attestations made at or after effective revocation. Historical attestations before revocation remain verifiable, subject to the supplied registry and key-custody policy.

## Assurance boundary

The registry signature proves integrity relative to the caller-pinned authority public key. It does not authenticate the authority's real-world identity, provide trusted time, establish organizational independence, or prove that a witness physically observed an event. The registry issuer, key custody, generation high-water store, and revocation publication channel require independent governance. No trust or scientific state is mutated.

## Acceptance criteria

- Registry signature, digest, schema, and key fingerprint verify.
- Unknown fields, duplicate identities/domains, malformed keys, and invalid lifecycle metadata fail closed.
- Minimum generation prevents accepting a stale registry snapshot.
- Bundle signatures are verified using registry keys.
- Witness role, identity, administration domain, and activation interval are enforced.
- Effective revocation blocks signatures at or after revocation while preserving historical verification before revocation.
- Registry tampering, authority substitution, and missing witness entries are detected.

## Progress

- Output ID: W27.10
- Implementation: submitted for review
- Validation: pending exact-head CI
- Files: src/imia/w27_10_witness_key_registry.py, tests/test_w27_10_witness_key_registry.py, this document
- Next gate: exact-head CI, then connect the registry to independently administered key custody and revocation publication.
