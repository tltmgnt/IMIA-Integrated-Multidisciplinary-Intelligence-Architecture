# M80 — Evidence Artifact Manifests and HMAC Reviewer Attestations Ω

## Objective
Add deterministic local evidence-artifact manifests and verifiable, context-bound reviewer attestations without claiming external source authentication or legal identity verification.

## Evidence artifact manifest
Each manifest records evidence ID, source URI, media type, version, SHA-256 of the imported bytes, observation/retrieval timestamp, retrieval method, source identity label, and provenance references. The manifest itself has a canonical SHA-256 fingerprint. `verify_content` recomputes the digest over supplied bytes and rejects changed content.

This milestone provides local import and integrity verification. It does not autonomously retrieve URLs, prove that a URI is authoritative, validate issuer identity, or establish chain-of-custody beyond caller-supplied metadata.

## Reviewer attestation
Reviewer attestations use HMAC-SHA256 over canonical JSON and bind claim ID, reviewer label, review digest, evidence-version digest, scope, issue timestamp, and key ID. Verification requires a caller-provided key resolver. Secrets are never embedded in source or stored in attestations.

HMAC is symmetric-key message authentication, not a public-key digital signature. It establishes that a holder of the shared key produced the MAC; it does not authenticate a person's civil identity, provide non-repudiation, or prove reviewer competence. Key distribution, rotation, revocation, protected storage, and trusted timestamps remain deployment responsibilities.

## Fail-closed integration contract
Callers should require a valid attestation before accepting a review as authenticated. The existing claim controller remains backward compatible and continues to label reviewer identity unauthenticated unless a later integration explicitly verifies the attestation. Invalid, missing, unknown-key, or context-mismatched attestations must not be treated as valid.

## Validation
Tests cover exact-byte manifest verification, tampered content, invalid URI, valid HMAC, signature tampering, wrong/unknown key, context mismatch, and weak secrets. Test execution and CI are reported separately from test presence.

## Scientific limits
No manifest or HMAC proves that evidence is true, that sources are independent, that an expert is qualified, or that a mathematical theorem is proved.
