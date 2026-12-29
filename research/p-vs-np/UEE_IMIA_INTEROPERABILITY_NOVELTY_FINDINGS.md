# UEE–IMIA Interoperability: Discovered Technical Novelties

**Discovery record date:** 2026-12-29  
**IMIA baseline inspected:** `1402161525bb61052a906170ba6d7846e9f03460`  
**Governance status:** UNDER REVIEW — documented design/implementation contributions; no claim of global priority, patentability, or scientific proof.

## Executive finding

The important discovery is not merely that two assurance frameworks each have six dimensions. It is that their dimensions are semantically non-isomorphic, and safe interoperability therefore requires typed, directional mappings plus explicit separation between assessment validity, event persistence, evidence/reproduction, and governance authorization.

The companion UEE importer adds a second contribution: exact-byte catalog/registry snapshot validation with source and digest provenance, without treating successful import as event coverage or claim acceptance.

## Finding 1 — Equal dimension counts do not imply equivalent assurance models

IMIA PR #1102 implemented an exhaustive typed crosswalk. Five operational dimensions map; UEE Verification is a gate-only concept; IMIA Recovery is host-specific. The types and round-trip tests make invalid semantic equivalence harder to express.

**Evidence:** merged IMIA PR #1102, merge commit
`901c80d42f1aaf1c68bc3e4fe2b576da79368847`.

**Novelty statement:** semantic non-isomorphism is represented as an explicit typed contract rather than a prose-only warning or a positional mapping.

## Finding 2 — Assurance is a composition of authorities, not a monolithic status

The repository's architecture assigns distinct authority to:
- canonical event identity and six-dimensional coverage: `assurance::registry`;
- append-only session history: `ResearchEventStore`;
- evidence and independent reproduction: `CampaignEvidenceRegistry`;
- claim transitions and authorization: TECT-X;
- reusable assessment-record validation and cross-repository import: UEE.

This prevents a valid local record from being mistaken for an end-to-end accepted claim.

**Novelty statement:** interoperability is constrained by explicit authority delegation and non-promotion invariants across multiple independently governed state systems.

## Finding 3 — Snapshot provenance and authenticity are distinct

UEE PR #5 imports exact catalog and registry bytes, computes SHA-256 digests, validates E001–E160 continuity, cross-checks duplicated event definitions, and verifies dependency-edge reciprocity and exclusion consistency.

**Evidence:** UEE PR #5 head
`ac4e72d234693cacd9c827bf97c459ee7059c6bc`; exact-head workflow
`52614066125` passed formatting, tests, and Clippy. PR was open/draft at
inspection; this is not an IMIA merge or released dependency.

**Novelty statement:** the import boundary combines snapshot-level byte provenance with semantic consistency checks while preserving the distinction between integrity and authenticity.

**Limit:** SHA-256 recomputation alone does not authenticate the source, prove repository trust, or prove that referenced implementations/tests exist or ran.

## Finding 4 — The 960-slot matrix is an obligation space, not a coverage result

The canonical inventory has 160 identified eventualities and six IMIA lifecycle dimensions, yielding 960 possible assessment slots. The number is useful for planning and gap accounting, but it is not a denominator of applicable controls until applicability is assessed, nor a numerator of verified controls.

**Novelty statement:** the framework explicitly distinguishes inventory cardinality, applicability, implementation, evidence, and verified coverage.

## Finding 5 — Event lifecycle coverage and TGA-Ω topology must remain orthogonal

IMIA's six lifecycle dimensions assess how eventualities are detected, classified, handled, persisted, recovered, and governed. TGA-Ω's ten dimensions assess system topology and state gaps. These are different analytical spaces and cannot be substituted or collapsed.

**Novelty statement:** a system can have a complete event-lifecycle assessment and still have unresolved structural/causal/temporal gaps; conversely, a low TGA gap score does not establish event handling or governance coverage.

## Finding 6 — Unknown mappings are first-class states

Unknown or unmapped event types must remain UNCLASSIFIED and trigger taxonomy investigation. Neither an E-code-shaped identifier nor a successful catalog import supplies missing event semantics or implementation evidence.

**Novelty statement:** taxonomy uncertainty is preserved as explicit state rather than silently coerced into a nearest category or successful mapping.

## Evidence ledger and state

| Artifact | Exact reference | Status |
|---|---|---|
| IMIA typed crosswalk | PR #1102 merge `901c80d42f1aaf1c68bc3e4fe2b576da79368847` | MERGED |
| UEE snapshot importer | PR #5 head `ac4e72d234693cacd9c827bf97c459ee7059c6bc` | OPEN / DRAFT |
| UEE exact-head CI | Run `52614066125` | PASSED at that UEE SHA |
| IMIA-side import adapter | Not implemented by this record | NOT IMPLEMENTED |
| End-to-end event/evidence/TECT-X flow | Not established by these artifacts | FURTHER TESTING |
| Independent reproduction of interoperability as a whole | Not recorded | NOT PERFORMED |

## Next research and engineering tests

1. Pin the UEE importer contract only after its PR is merged and versioned.
2. Add an IMIA read-only import adapter that validates the source commit and exact bytes, then resolves IDs through the existing canonical registry.
3. Bind each imported event occurrence to ResearchEventStore without creating a second event journal.
4. Resolve evidence only through CampaignEvidenceRegistry; require independent execution identities and matching outputs for reproduction.
5. Require explicit TECT-X authorization for governed claim transitions.
6. Test stale snapshots, changed catalog bytes, non-reciprocal dependencies, duplicate IDs, missing event definitions, registry drift, process interruption, replay, and authorization failure.
7. Do not promote E001–E160 mappings or any of the 960 assessment slots without event-specific exact-SHA implementation and test evidence.

## Claim boundary

This record documents implementation and architectural contributions discovered in the named repositories. It does not establish worldwide novelty or priority, patentability, source authenticity, exhaustive event enumeration, full runtime coverage, scientific truth, or any result concerning P versus NP. Independent review and reproduction remain necessary for stronger claims.
