# M65 — Cross-Domain Evidence Resolution

## Objective

M64 validates the structure of a researcher-supplied cross-domain correspondence.
Its evidence references were identifiers only. M65 resolves those identifiers
against IMIA's existing `CampaignEvidenceRegistry` so a structurally valid
mapping cannot proceed with missing or malformed evidence records.

## Behavior

- Reuse M64 structural validation; malformed mappings never reach evidence resolution.
- Resolve every declared evidence ID through `CampaignEvidenceRegistry.resolve_evidence`.
- Require each resolved record to pass its native `EvidenceRecord.validate()` check.
- Capture the source ID, exact locator, evidence type, and record digest.
- Block unknown IDs, invalid records, and duplicate evidence references.
- Produce a deterministic digest of the resolved evidence snapshot.

## Assurance boundary

A resolved record is not necessarily relevant to the proposed correspondence.
The digest detects changes relative to the captured record; it does not
authenticate a publisher, prove the source is genuine, or show that evidence
supports the mapping. The result remains PROPOSED. It never promotes a claim,
establishes equivalence, or verifies a theorem.

## Acceptance criteria

1. Valid mappings with registered evidence remain PROPOSED.
2. Unknown evidence IDs fail closed.
3. Invalid metadata and duplicate references fail closed.
4. Evidence snapshot digests are deterministic and change when record content changes.
5. Evidence support and source authenticity remain explicitly false.
6. Synthetic fixtures are labeled as such and are not scientific findings.

## Files

- `src/imia/cross_domain_evidence.py`
- `tests/test_cross_domain_evidence.py`
