# UEE–IMIA Interoperability: Discovered Technical Novelties

**Date:** 2026-12-29  
**Governance:** UNDER REVIEW. This records implementation-backed design findings, not a claim of worldwide priority, patentability, or scientific proof.

## Executive finding

Safe interoperability between UEE and IMIA requires explicit semantic mapping and separation of assessment validity, event persistence, evidence/reproduction, and governance authorization. Their six-dimensional models are not semantically isomorphic.

## 1. Typed semantic non-isomorphism

IMIA PR #1102 merged at `901c80d42f1aaf1c68bc3e4fe2b576da79368847`. Five operational mappings are encoded in directional types. UEE Verification is a verification gate only; IMIA Recovery is host-specific. This rejects the unsafe assumption that equal cardinality or positional correspondence implies semantic equivalence.

## 2. Composed assurance authorities

- Canonical IMIA registry: event identity, applicability, and coverage.
- ResearchEventStore: append-only event history.
- CampaignEvidenceRegistry: evidence and independent reproduction records.
- TECT-X: governed claim transitions and authorization.
- UEE: reusable assessment validation and cross-repository interoperability.

No one local status substitutes for the others. Import success does not imply coverage PASS, reproduction, or TECT-X authorization.

## 3. Snapshot provenance versus authenticity

UEE PR #5, inspected open/draft at `ac4e72d234693cacd9c827bf97c459ee7059c6bc`, exact-head CI #52614066125 passed format, tests, and Clippy. Its importer validates exact catalog/registry bytes, computes SHA-256 digests, checks E001–E160 continuity, cross-checks duplicated definitions, validates dependency reciprocity, and preserves exclusion semantics.

This makes the supplied snapshot reproducibly identifiable and structurally checked. SHA-256 alone does not authenticate a source, establish repository trust, or prove handlers/tests ran. PR #5 is not a released dependency or IMIA runtime integration.

## 4. Assessment cardinality is not coverage

160 events × 6 lifecycle dimensions = 960 possible assessment slots. This is not 960 applicable controls, implemented controls, or verified results. Applicability and evidence must be evaluated per event and dimension.

## 5. Lifecycle coverage is orthogonal to TGA topology

IMIA's six event-lifecycle dimensions assess detection, classification, handling, evidence persistence, recovery, and governance. TGA-Ω's ten dimensions assess structural/system-state gaps. Neither model substitutes for the other.

## 6. Unknown semantics must remain explicit

Unknown or unmapped event types remain UNCLASSIFIED. An E-code identifier or valid snapshot import does not supply missing event meaning or implementation evidence.

## Evidence and limitations

| Item | Evidence / status |
|---|---|
| IMIA typed crosswalk | PR #1102 merged, `901c80d42f1aaf1c68bc3e4fe2b576da79368847` |
| UEE snapshot importer | PR #5 open/draft at inspected SHA above |
| UEE exact-head CI | #52614066125 passed at that SHA |
| IMIA-side importer | NOT IMPLEMENTED |
| End-to-end persistence/evidence/TECT-X flow | NOT ESTABLISHED |
| Independent reproduction of full interoperability | NOT PERFORMED |

## Next engineering work

After UEE PR #5 is merged and versioned, implement a read-only IMIA adapter that resolves IDs through the canonical registry, records occurrences through ResearchEventStore, resolves evidence through CampaignEvidenceRegistry, and delegates authorization to TECT-X. Do not create another registry. Test stale snapshots, byte drift, duplicate/missing IDs, dependency inconsistency, interrupted writes, replay, and authorization failure.

## Claim boundary

These are repository-backed architectural and implementation findings. They do not establish global novelty/priority, patentability, source authenticity, catalog exhaustiveness, full runtime coverage, scientific truth, or any P-vs-NP result.