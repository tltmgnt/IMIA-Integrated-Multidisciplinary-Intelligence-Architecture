# Authenticated Governance Records Ω

This milestone adds signed, version-bound governance attestations. A reviewer submits an HMAC-SHA256 signature over a canonical payload binding actor, declared role, node, artifact version and digest, evidence digest, decision, rationale, and issue time. The service checks the provisioned principal's role, verifies the signature, rejects future-dated attestations and stale artifact/evidence pins, then writes the attestation and applies the registry review transition in one SQLite transaction.

## Key management and identity limits

HMAC demonstrates possession of a shared secret provisioned for a principal. It does **not** prove a real-world identity, institutional affiliation, legal authority, or non-repudiation. The caller/deployment must provision keys securely, protect them, rotate and revoke them, and bind principal identifiers to an external identity provider or hardware-backed signing system. Secrets are held in process memory and are not stored in SQLite. The included signature helper is for canonicalization/testing; production signing should occur in a separately controlled client or identity service.

## State and audit behavior

- Approval is bound to the current node version, artifact digest, and reproduction-record digest.
- Role authorization is checked against the configured principal record.
- Stale dependency closures and blocked dependency gates cannot be approved.
- Rejections set review pending and invalidate descendants.
- Attestation metadata and the registry transition are committed together in the same SQLite database transaction.
- History exposes recorded decisions and payload digests; this is not a tamper-proof external audit log.

## Compatibility warning

The legacy `TemporalRegistry.review(node, approved)` API remains available for existing prototype tests and callers. It is not cryptographically protected. This milestone provides a signed review path but does not yet make it the mandatory boundary for every state transition. Do not treat the repository as production-authorized governance until legacy paths are gated and a real identity/key-management integration is deployed.

## Validation

Run `python -m unittest discover -s tests -p 'test_governance_authority.py'`. Five tests are authored for signed approval, tampering, role/evidence-pin enforcement, future timestamps, and stale versions. Test execution and CI remain to be verified.
