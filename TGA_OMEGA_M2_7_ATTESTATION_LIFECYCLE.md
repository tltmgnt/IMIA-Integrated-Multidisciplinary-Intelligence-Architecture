# TGA-Ω∞ M2.7 — Append-only attestation lifecycle

## Scope

M2.7 adds lifecycle events for the unsigned TGA integrity sidecar introduced in M2.6. It reuses the existing SQLite-backed `ResearchEventStore`; it does not create a parallel event journal, evidence registry, or claim-governance authority.

## Event flow

1. `record_tga_attestation` reconstructs the ScientificSystem from the envelope, checks the retained source snapshot digest and native projection, creates the M2.6 content/version binding, and appends `TGA_INTEGRITY_ATTESTATION_RECORDED`.
2. `revalidate_tga_attestation` resolves the exact original record by event sequence, verifies the original event through the ResearchEventStore hash chain, and checks the sidecar against the supplied current envelope and expected adapter version.
3. A matching binding appends `TGA_INTEGRITY_ATTESTATION_REVALIDATED`.
4. A content, projection, or adapter-version mismatch appends `TGA_INTEGRITY_ATTESTATION_INVALIDATED` with the observed status and reasons.

The original record is never edited or deleted. Follow-up events link to its sequence and event digest. The event store's append API verifies contiguous sequence numbers and hash-chain continuity.

## Assurance boundaries

- The sidecar remains unsigned. It does not authenticate the attestation author, establish trusted time, prove source origin, or establish scientific truth.
- The lifecycle `actor` is audit-context text, not an authenticated identity.
- A successful revalidation means only that the unsigned content/version binding matches the supplied envelope and expected adapter-version context.
- An invalidation event is an audit record; it does not automatically alter a TECT-X claim state or promote/demote evidence.
- CampaignEvidenceRegistry remains the evidence/reproduction authority, and TECT-X remains the claim-governance authority.
- ResearchEventStore hash chaining detects inconsistent persisted history under its verification model; it is not an external signature or tamper-proof archive.

## Regression coverage

The focused tests cover initial record creation, append-only history preservation, unchanged-state revalidation, state-revision invalidation, adapter-version drift, projection mismatch, invalid references, and required audit context.

## Acceptance status

Implementation and regression tests are authored. Exact-head CI, independent clean-checkout reproduction, and any formal refinement proof remain pending until evidence is produced by the corresponding checks. No claim of trusted provenance or scientific correctness is made.
