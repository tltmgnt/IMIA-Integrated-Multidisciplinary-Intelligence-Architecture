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

## Proposed versioned IMIA coverage export

UEE PR #2 proposes schema `1.0.0` with `taxonomy_version`,
`source_repository`, `source_commit`, event rows, explicit applicability,
six source statuses, exclusion reason, implementation/test references, and
tested commit. It preserves IMIA's source statuses rather than coercing them
into UEE's local status enum. In particular:

- source `PASS` remains host-reported PASS, not UEE `Verified`;
- source `FAIL` remains a failure and is not automatically
  `RegressionDetected`;
- `NOT_APPLICABLE` requires all six dimensions excluded with a reason;
- absent event rows are not implicit PASS or implicit exclusion;
- digest-backed evidence and independent verifier provenance remain later
  contract extensions.

This is the preferred future adapter direction, subject to upstream PR review,
merge, release/version pinning, and exact-head evidence.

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

1. Use the UEE model only through an explicit versioned adapter.
2. Preserve the native UEE dimension and IMIA dimension identifiers in records.
3. Reject ambiguous or many-to-one mappings unless a reviewed mapping rule exists.
4. Preserve exact artifact digests, source commits, outcomes, and provenance.
5. Delegate event identity and IMIA coverage decisions to the canonical IMIA registry.
6. Delegate claim-state authorization to TECT-X.
7. Delegate independent reproduction authority to CampaignEvidenceRegistry.
8. Test malformed, duplicate, stale, incomplete, conflicting, and tampered mappings.
9. Never treat successful UEE local validation as end-to-end IMIA assurance.
