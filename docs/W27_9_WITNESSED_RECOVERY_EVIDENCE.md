# W27.9 — Witnessed Recovery-Rehearsal Evidence

## Objective

Bind a W27.8 recovery-drill report to externally supplied retention evidence, a separately administered monotonic high-water observation, and a quorum of Ed25519 witness attestations. The result is a portable, digest-addressed evidence bundle.

## Inputs

- A passed W27.8 report with an intact canonical report digest.
- Retention evidence identifying provider, tenant, immutable-retention mode, object locator, archive digest, retention expiry, observation time, administration domain, and evidence reference.
- Monotonic evidence identifying source, sequence, snapshot digest, observation time, administration domain, and evidence reference.
- At least two independent-observer attestations signing the exact canonical bundle-core digest, each with a distinct administration-domain label.
- Caller-supplied witness public keys.

## Acceptance criteria

- Reject malformed or modified W27.8 reports and failed drills.
- Require retained-object digest to equal the W27.8 archive digest.
- Require declared immutable-retention mode and retention administration distinct from the project domain.
- Require monotonic sequence not below the W27.8 observed high-water mark and a distinct administration domain from project and retention.
- Verify Ed25519 witness signatures over the exact evidence bundle digest.
- Require at least two witnesses with distinct IDs and administration-domain labels, distinct from all other supplied domains.
- Reject signature replay after any bundle-core field changes.
- Produce a canonical digest-bound bundle and detect subsequent tampering.
- Preserve the boundary that evidence validation does not prove actual rehearsal execution, trusted time, identity, or genuine administrative independence.

## Evidence schemas

The retention schema is imia.external-retention-evidence.v1 and requires object_sha256, retention_mode (WORM or OBJECT_LOCK_COMPLIANCE), provider, account_or_tenant, object_locator, administration_domain, timezone-aware retention_until and observed_at, and evidence_reference.

The monotonic schema is imia.monotonic-high-water-evidence.v1 and requires non-negative sequence, snapshot_sha256, source_id, administration_domain, timezone-aware observed_at, and evidence_reference.

Witness statements use role independent_observer. The signed message binds schema, bundle digest, witness ID, role, observation time, and administration-domain label.

## Security and assurance boundary

The module verifies signatures against public keys supplied by its caller. It does not authenticate the registry, public-key owner, witness identity, cloud provider, object-lock configuration, source administration, or timestamp. Domain labels are assertions, not proof of organizational separation. A retention reference is not a provider API attestation unless independently retrieved and verified. A monotonic record is not tamper-resistant merely because it is represented in this bundle.

The bundle is a structured evidence-verification result, not proof that a real-world recovery rehearsal occurred. Actual process/host/database fault injection, restore execution, independently administered retention, monotonic source operation, trusted time, and witness governance remain deployment and audit requirements. No state is mutated.

## Progress

- Output ID: W27.9
- Implementation: submitted for review
- Validation: pending exact-head CI
- Files: src/imia/w27_9_witnessed_recovery_evidence.py, tests/test_w27_9_witnessed_recovery_evidence.py, this document
- Next gate: exact-head CI, then an externally administered and independently witnessed rehearsal with provider/source records verified out of band.


Implementation hardening: the bundle retains each witness signature so a reviewer can re-verify signatures offline against the supplied public-key registry. The verifier recomputes the bundle digest and verifies every retained signature; it does not merely trust a stored verification flag.
