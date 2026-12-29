# UEE-to-IMIA Assurance Integration Mapping

## Status and authority

This document defines a conservative integration boundary between
[Universal Eventuality Engineering](https://github.com/tltmgnt/Universal-Eventuality-Engineering)
and IMIA assurance.

UEE main at the inspected baseline (`28d424b27227635913f6e250a7253e964f73462d`)
contains the initial six-dimension model (Detection, Classification, Handling,
Persistence, Governance, Verification). UEE PR #1 proposes the IMIA-aligned
Detection, Classification, Handling, Evidence, Recovery, Governance dimensions
and reserves E001–E160 as unapproved namespace slots with 960
`NOT_ASSESSED` obligations. UEE PR #2 proposes a versioned, applicability-
preserving IMIA coverage export contract. Both UEE PRs were open at inspection;
their proposed contracts are not treated as merged or released dependencies.

UEE is a reusable assessment model. Its core crate validates assessment-record
structure, evidence metadata shape, and local status consistency. It is not the
IMIA event taxonomy, durable event store, identity provider, authorization
engine, or claim-governance authority.

IMIA's existing `assurance::registry` remains authoritative for IMIA event
identifiers, mappings, and six registry coverage dimensions. TECT-X remains
the claim/evidence state-transition governance authority. CampaignEvidenceRegistry
remains the authority for independent-reproduction records. ResearchEventStore
remains authoritative for event history.

## Dimension correspondence

**Current-main adapter:** the two six-dimension models are not isomorphic.
An adapter must not silently rename fields or infer that one dimension
satisfies another.

**Proposed UEE taxonomy/IMIA contract:** UEE PR #1 changes the core model to
the same six labels used by IMIA, and UEE PR #2 explicitly defines the IMIA
coverage interchange. Until those PRs merge and their schemas are versioned,
they are candidate contracts only. Even after adoption, matching labels do
not make source PASS equivalent to UEE Verified or to TECT-X authorization.

| UEE dimension | Closest IMIA concept | Adapter rule |
|---|---|---|
| Detection | Detection | May map only when the event-specific detector and test evidence are explicitly bound. |
| Classification | Classification | May map only when the IMIA event classification is explicit and versioned. |
| Handling | Handling | May map only when the handler and expected disposition are registered. |
| Persistence | Evidence persistence | Conditional only: durable assessment-record persistence is not automatically proof that the authoritative event/evidence stores persisted the event. |
| Governance | Governance | May map only with a TECT-X decision reference and the relevant authorization policy evidence. |
| Verification | Technical verification evidence | Does **not** map to IMIA Recovery. Verification and recovery are separate obligations; recovery needs its own recovery procedure, durable recovery observation, and governance evidence. |

## Implemented versioned IMIA-to-UEE coverage export

The integration direction is **IMIA → UEE**, not UEE → IMIA: IMIA owns the
event definitions, applicability decisions, and six-dimensional coverage.
UEE PR #2 supplies the receiving interchange contract. IMIA now implements
the read-only exporter `assurance::uee_export::export_uee_coverage_v1`
and pins the candidate v1.0.0 JSON Schema at
`assurance/schemas/imia-coverage-export.v1.schema.json`.

The schema was copied from UEE PR #2 head
`b6b1f361449f854310724c3ac60a503698fe617a`. That upstream PR remains open,
so this is a **provisional pinned contract**, not a released dependency.
The exporter reuses IMIA's `EventCoverage` validator and emits
`taxonomy_version`, `source_repository`, `source_commit`, event rows,
explicit applicability, six source statuses, exclusion reason, implementation
and test references, and tested commit.

Executable conformance is split across two checks:

- Rust unit tests require deterministic exporter output to match the shared
  fixture byte-for-byte and reject invalid event IDs, malformed source commits,
  missing PASS provenance, and invalid exclusions.
- `assurance/tests/validate_uee_contract.py` validates the shared fixture
  against the pinned Draft 2020-12 schema and applies negative mutations for
  unsupported versions, unknown fields/statuses, missing PASS provenance,
  empty exclusion reasons, and partial exclusions. The
  `assurance-orchestrator.yml` workflow runs this check.

The interchange preserves source semantics:

- source `PASS` remains host-reported PASS, not UEE `Verified`;
- source `FAIL` remains a failure and is not automatically
  `RegressionDetected`;
- `NOT_APPLICABLE` requires all six dimensions excluded with a reason;
- absent event rows are not implicit PASS or implicit exclusion;
- digest-backed evidence and independent verifier provenance remain later
  contract extensions.

This is a read-only export. It does not import UEE status into IMIA, update the
canonical registry, authorize TECT-X transitions, or promote claims.

## Evidence rules

- UEE's `Verified` status is local assessment-record consistency. It is not a claim that an external test ran, that an artifact is authentic, or that an independent reproduction occurred.
- SHA-256 syntax validation is not the same as recomputing a digest from trusted artifact bytes.
- A full commit-SHA-shaped string is not proof that the commit exists, is trusted, or was the tested source.
- Passing evidence must be bound to exact input, artifact bytes, tool/version, source commit, and applicable event/dimension.
- Failed, inconclusive, disputed, missing, and stale evidence remain distinct records and cannot be promoted.
- Unknown or unmapped events must fail closed and be investigated; no synthetic E001–E160 meanings may be inferred from identifiers.

## The 960-obligation assessment target

If and when the approved IMIA taxonomy contains 160 eventualities and each applies to
six dimensions, the assessment space contains 960 event-dimension obligations.
This is a planning cardinality, not a coverage result. Applicability, exclusions,
event definitions, owners, tests, and evidence requirements must be approved and
versioned before numerators or completion claims are reported.

## Integration acceptance

1. Use the UEE model only through the explicit versioned IMIA-to-UEE exporter and pinned interchange schema.
2. Preserve the native UEE dimension and IMIA dimension identifiers in records.
3. Reject ambiguous or many-to-one mappings unless a reviewed mapping rule exists.
4. Preserve exact artifact digests, source commits, outcomes, and provenance.
5. Delegate event identity and IMIA coverage decisions to the canonical IMIA registry.
6. Delegate claim-state authorization to TECT-X.
7. Delegate independent reproduction authority to CampaignEvidenceRegistry.
8. Test malformed, duplicate, stale, incomplete, conflicting, and tampered mappings; schema tests do not replace Rust semantic checks.
9. Never treat successful UEE local validation as end-to-end IMIA assurance.

## 2026-12-29 interoperability novelty update

The merged IMIA PR #1102 (`901c80d42f1aaf1c68bc3e4fe2b576da79368847`) encodes the UEE/IMIA semantic mismatch with directional types: five operational correspondences, UEE Verification as a gate-only concept, and IMIA Recovery as host-specific. Equal six-dimension cardinality is not semantic equivalence.

The companion UEE PR #5 importer (inspected open/draft at `ac4e72d234693cacd9c827bf97c459ee7059c6bc`; exact-head CI #52614066125 passed format/tests/Clippy) validates exact catalog/registry bytes, SHA-256 snapshot digests, E001–E160 continuity, duplicated definition consistency, dependency reciprocity, and exclusion semantics. This is not a released dependency or an IMIA runtime importer. SHA-256 integrity is not source authenticity.

Keep canonical event identity/coverage, ResearchEventStore history, CampaignEvidenceRegistry evidence/reproduction, and TECT-X claim authorization as separate authorities. A valid import does not create a coverage PASS or authorize a claim. The 160×6=960 figure is a possible assessment space, not a verified coverage count. Six lifecycle dimensions remain distinct from TGA-Ω's ten topology dimensions. Unknown event semantics remain UNCLASSIFIED.

No runtime importer, coverage state, evidence record, or TECT-X transition is added by this documentation. See [novelty findings](../research/p-vs-np/UEE_IMIA_INTEROPERABILITY_NOVELTY_FINDINGS.md).
