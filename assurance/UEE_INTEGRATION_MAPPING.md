# UEE ↔ IMIA Assurance Integration Mapping

**Current baseline:** IMIA `main` at `1402161525bb61052a906170ba6d7846e9f03460` (2026-12-29).  
**Crosswalk implementation:** IMIA PR #1102, merged at `901c80d42f1aaf1c68bc3e4fe2b576da79368847`.  
**Companion importer:** UEE PR #5, draft/open at inspected head `ac4e72d234693cacd9c827bf97c459ee7059c6bc`; exact-head CI run `52614066125` passed formatting, tests, and Clippy. It is not yet a released dependency or merged IMIA runtime integration.

## Purpose and current status

This document records the conservative, versioned boundary between
[Universal Eventuality Engineering](https://github.com/tltmgnt/Universal-Eventuality-Engineering)
and IMIA assurance. IMIA owns its event taxonomy, applicability decisions,
coverage state, durable event history, evidence resolution, and claim
governance. UEE supplies a reusable assessment model and an explicit
interoperability/import boundary.

The merged IMIA crosswalk is implemented in
`assurance/src/uee_compat.rs`. The companion UEE catalog importer is
implemented on UEE PR #5, not in this IMIA repository. The latter validates
a supplied canonical catalog/registry snapshot and records byte-level
provenance; it does not alter IMIA's canonical registry or authorize a claim
transition.

## Novelty findings

### 1. Typed semantic non-isomorphism

Both models expose six dimensions, but equal cardinality does not imply equal
meaning. The merged crosswalk encodes five operational correspondences:

| UEE v1 | IMIA | Mapping |
|---|---|---|
| Detection | Detection | Operational |
| Classification | Classification | Operational |
| Handling | Handling | Operational |
| Persistence | EvidencePersistence | Operational, subject to host persistence evidence |
| Governance | Governance | Operational, subject to TECT-X decision evidence |
| Verification | — | Verification gate only; not an IMIA operational dimension |
| — | Recovery | Host-specific; no UEE v1 operational equivalent |

The Rust types distinguish `UeeToImiaTarget::VerificationGateOnly` from
operational mappings and `ImiaToUeeTarget::HostSpecific` for Recovery.
Round-trip tests cover the five operational pairs. This prevents a positional
six-to-six mapping from silently conflating verification with recovery.

### 2. Separate assurance planes and authority ownership

The integration is deliberately compositional, not a replacement authority:

- `assurance::registry` owns canonical IMIA event IDs, mappings, applicability,
  and six-dimensional coverage.
- `ResearchEventStore` owns append-only, hash-chained session event history.
- `CampaignEvidenceRegistry` resolves evidence and independently reproduced
  campaign records.
- TECT-X owns governed claim-state transitions and authorization.
- UEE validates its own versioned assessment records and interoperability
  contracts; it does not replace any of the above.

A successful UEE assessment or import is not an IMIA coverage PASS, evidence
registration, independent reproduction, or TECT-X authorization.

### 3. Byte-level snapshot provenance is not authenticity

UEE PR #5 adds an importer that accepts exact catalog and registry bytes plus
a source commit reference; computes SHA-256 digests; checks the complete
E001–E160 inventory; cross-checks duplicated definition fields; validates
dependency-edge consistency; and preserves all-or-none exclusion semantics.
It also uses typed directional crosswalks.

This supports reproducible identification and structural validation of the
supplied snapshot. It does **not** prove that the repository/commit is trusted,
that the source bytes are authentic, that the catalog is exhaustive, or that
the declared handlers/tests actually ran. A digest is an integrity identifier,
not a signature or trust root.

### 4. Coverage cardinality is a planning measure, not a result

The current 160-event inventory multiplied by six IMIA coverage dimensions
yields 960 possible assessment slots. It does not establish 960 applicable
controls, 960 implemented controls, or any verified coverage percentage.
Applicability and event-specific evidence must be evaluated independently.

### 5. Event coverage and TGA topology are different models

IMIA's six event-lifecycle coverage dimensions (Detection, Classification,
Handling, EvidencePersistence, Recovery, Governance) are not interchangeable
with TGA-Ω's ten structural/functional/temporal/dependency/constraint/causal/
evidence/recovery/governance/learning dimensions. The former assesses
event-handling obligations; the latter analyzes system-state gaps. One must
not be substituted for the other.

## Interoperability invariants

1. Preserve native UEE and IMIA dimension identities and schema versions.
2. Reject ambiguous, positional, or unreviewed many-to-one mappings.
3. Keep UEE Verification gate-only and IMIA Recovery host-specific.
4. Preserve source statuses; never promote source PASS to UEE Verified or
   TECT-X SUPPORTED/REPRODUCED.
5. Treat absent rows as unassessed, not PASS or excluded.
6. Require all six IMIA dimensions to be excluded together with a reason when
   the event is NOT_APPLICABLE.
7. Bind imported snapshots to exact bytes, source repository, paths, schema,
   source commit, and SHA-256 digests.
8. Delegate evidence resolution to CampaignEvidenceRegistry and claim
   authorization to TECT-X.
9. Preserve unknown/unmapped events as unclassified; never infer event
   semantics from an E-code alone.
10. Treat stale, contradictory, malformed, or incomplete provenance as
    fail-closed conditions.

## Evidence and limitations

- IMIA PR #1102 merged at `901c80d42f1aaf1c68bc3e4fe2b576da79368847`.
- UEE PR #5 was inspected as open/draft at
  `ac4e72d234693cacd9c827bf97c459ee7059c6bc`; its exact-head run
  `52614066125` passed Rust formatting, tests, and Clippy.
- The UEE PR #5 result is evidence about that UEE commit only. It does not
  verify an IMIA-side importer, runtime persistence, CampaignEvidenceRegistry
  integration, TECT-X integration, or end-to-end independent reproduction.
- No canonical E001–E160 coverage row is promoted by this mapping.
- No claim of catalog exhaustiveness, scientific truth, or P-vs-NP resolution
  follows from these interoperability artifacts.

## Next justified integration work

Implement an IMIA-side, read-only adapter only after the UEE import contract
is merged/version-pinned. It should bind a validated catalog reference to
existing event identities and preserve provenance, then hand event occurrences
to ResearchEventStore, evidence references to CampaignEvidenceRegistry, and
any proposed claim transition to TECT-X. It must not create a parallel
registry or promote coverage from catalog membership. Add cross-store drift,
stale-snapshot, duplicate-occurrence, interruption/replay, and authorization
failure tests before changing any canonical coverage state.
