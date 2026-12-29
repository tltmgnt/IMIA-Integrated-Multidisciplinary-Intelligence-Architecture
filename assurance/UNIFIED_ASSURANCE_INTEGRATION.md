# IMIA Ω∞ Unified Assurance Integration

**Status:** Initial executable integration contract; subsystem adapters and exact-head hosted verification remain pending.

## Purpose

This increment adds a single fail-closed composition layer over five assurance directions:

1. temporal consistency;
2. evidence-to-authorization separation;
3. governed recovery;
4. typed mathematical adjudication;
5. universal eventuality readiness.

It does not replace ResearchEventStore, CampaignEvidenceRegistry, TECT-X, the durable approval guard, the Rust CNF verifier, or Lean specifications. Those remain the authorities for their respective records and decisions.

## Implemented contracts

| Area | Executable contract | Safety property |
|---|---|---|
| Temporal consistency | `reconcile_temporal` | Detects duplicate/conflicting occurrences, per-source non-increasing sequence values, future timestamps, malformed digests and missing identity. Never rewrites history. |
| Evidence / authorization | `authorize_action` | Verified evidence is insufficient without a separate, live, unrevoked policy decision and independent authorizer. |
| Governed recovery | `validate_recovery` | Requires authorization by the same actor recorded on the recovery observation, a durable receipt digest and a distinct recovery observation no earlier than the original event. |
| Mathematical adjudication | `adjudicate_mathematical_claim` | Requires syntax, semantics, certificate, provenance, independent reproduction and governance to be verified. |
| Eventuality | `eventuality_dispatch` | Delegates unknown, unmapped and incomplete-event decisions to the canonical `assurance::registry::dispatch_decision`; no parallel event inventory or coverage ledger is introduced. |
| Composition | `compose_assurance` | Overall acceptance is conjunctive; no subsystem score compensates for a failed or missing gate. |

## UEE integration boundary

The reusable UEE assessment model is documented in
[`assurance/UEE_INTEGRATION_MAPPING.md`](UEE_INTEGRATION_MAPPING.md).
UEE's six dimensions are not identical to IMIA's registry dimensions:
UEE Verification is not IMIA Recovery, and UEE Persistence does not by itself
prove persistence in ResearchEventStore or CampaignEvidenceRegistry. A
versioned adapter must preserve both native dimension identities and delegate
IMIA event coverage to the canonical registry. The 160 × 6 = 960 assessment
space is a planning target only; it is not a coverage claim.

## UEE coverage interchange implementation

IMIA exports its authoritative six-dimensional `EventCoverage` records through
`assurance::uee_export::export_uee_coverage_v1`. The v1 schema is pinned at
`assurance/schemas/imia-coverage-export.v1.schema.json` from UEE PR #2 head
`b6b1f361449f854310724c3ac60a503698fe617a`. The upstream PR is still open,
so this remains a provisional, explicitly versioned contract.

The exporter is read-only and delegates semantic checks to IMIA's existing
`coverage_report` validator. Rust tests check deterministic output against
the shared fixture. The assurance-orchestrator workflow separately validates
that fixture against Draft 2020-12 JSON Schema and tests malformed versions,
unknown fields/statuses, missing PASS provenance, and invalid exclusions.

The interchange preserves host-reported statuses; it does not promote PASS to
UEE Verified, establish artifact authenticity, prove that referenced tests
actually ran, or authorize TECT-X transitions. Duplicate event IDs and
cross-field semantic constraints remain Rust responsibilities. Absent rows
remain unassessed; no complete 960-obligation coverage claim is made.

## Important limitations

- Temporal sequence checks assume observations are supplied in source-observation order. This function is not a distributed clock or consensus protocol.
- Digest syntax is checked, but digest-to-artifact verification belongs to the authoritative evidence adapter.
- The authorization context is a typed policy result supplied by the host. This library does not authenticate identities, evaluate organizational policy, or mint credentials.
- Recovery validation does not perform database reconciliation or append the recovery event. The existing approval registry and ResearchEventStore remain responsible.
- Mathematical adjudication composes typed statuses; it does not parse or prove DRAT semantics and does not establish a P-vs-NP theorem.
- Eventuality dispatch reuses the canonical Rust registry and its six-dimensional PASS requirements. This adapter does not create event handlers, promote mappings, or change catalog coverage.
- No Lean/Rust refinement theorem is claimed.

## Verification

Inline unit tests cover positive, negative and boundary cases for all five directions, including delegation to the canonical registry. The exact-head CI run must still be inspected after every source change. The existing `assurance-orchestrator.yml` and `universal-eventuality-registry.yml` workflows include `assurance/**` paths and will exercise the Rust crate on the PR.

Acceptance requires exact-head CI, inspection of all job logs, independent reproduction and review of residual limitations. Until then, this increment is implemented but not independently verified.


## Engineering continuity

The PR #1094 repair cycle is recorded as M14.15 in `docs/CUMULATIVE_ENGINEERING_CURRICULUM.md` and in `research/p-vs-np/RESEARCH_CONTINUITY_REGISTER.md`. Its disposition remains UNDER REVIEW until checks run against the final PR head and independent reproduction is recorded.


## UEE–IMIA novelty findings (2026-12-29)

The merged IMIA PR #1102 (`901c80d42f1aaf1c68bc3e4fe2b576da79368847`) makes the six-dimension semantic mismatch explicit in Rust types: five operational mappings, UEE Verification as gate-only, and IMIA Recovery as host-specific. This is not a positional six-to-six equivalence.

The companion UEE PR #5 adds an exact-byte catalog/registry importer with SHA-256 snapshot digests, E001–E160 continuity checks, duplicated-definition consistency checks, dependency reciprocity checks, and all-or-none exclusion semantics. Its inspected head was `ac4e72d234693cacd9c827bf97c459ee7059c6bc`; exact-head CI run `52614066125` passed format, tests, and Clippy. That PR was still open/draft; it is not yet an IMIA runtime dependency.

These findings reinforce the authority boundaries already stated above: canonical registry owns event identity/coverage; ResearchEventStore owns append-only history; CampaignEvidenceRegistry owns evidence and reproduction records; TECT-X owns claim governance. UEE import/validation cannot promote coverage or claims. SHA-256 establishes byte-level consistency only, not authenticity. The 960 (160×6) matrix is a possible assessment space, not a verified coverage count, and the six lifecycle dimensions remain distinct from TGA-Ω's ten topology dimensions.

The IMIA-side importer, end-to-end persistence/evidence/TECT-X flow, and independent reproduction remain NOT IMPLEMENTED / NOT PERFORMED. See [`research/p-vs-np/UEE_IMIA_INTEROPERABILITY_NOVELTY_FINDINGS.md`](../research/p-vs-np/UEE_IMIA_INTEROPERABILITY_NOVELTY_FINDINGS.md) and curriculum module M14.18.
