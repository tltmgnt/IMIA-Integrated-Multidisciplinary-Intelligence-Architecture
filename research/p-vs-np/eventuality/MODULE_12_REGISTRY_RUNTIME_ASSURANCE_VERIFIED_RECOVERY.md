# Module 12 — Registry, Runtime Assurance & Verified Recovery

**Governance:** IN PROGRESS — exact-head verification and end-to-end recovery evidence outstanding.  
**Primary foundation:** PR #1021 (merged).  
**Follow-up repair work:** PR #1045 (open, draft; do not merge as part of this cycle).  
**Repository:** `tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture`.

## 1. Purpose and acceptance boundary

Module 12 establishes the canonical eventuality inventory, machine-readable registry, Rust runtime contracts, fail-closed dispatch boundary, six-dimensional coverage accounting, and evidence/governance integration requirements. It is a curriculum specification and implementation record, not a claim that every event has an executable handler.

Completion requires exact-head CI, event-specific executable coverage, durable evidence, safe recovery, TECT-X authorization, adversarial testing, and independent reproduction where applicable. Passing registry validation does not establish runtime correctness or a P-vs-NP theorem.

## 2. Learning objectives

1. Model triggers, preconditions, responses, transitions, evidence, recovery and terminal dispositions as explicit event contracts.
2. Preserve the canonical E001–E160 identities and source catalog fields.
3. Validate JSON Schema contracts, registry/catalog consistency, dependency integrity and evidence-bearing status.
4. Enforce typed Rust classification and fail-closed dispatch.
5. Distinguish candidate classification from durable recording, evidence resolution, independent reproduction and TECT-X authorization.
6. Measure detection, classification, handling, evidence, recovery and governance independently.
7. Preserve negative outcomes and superseding recovery records without erasing history.

## 3. Scope and source-of-truth boundaries

| Artifact/component | Authoritative responsibility | Not equivalent to |
|---|---|---|
| `EVENTUALITY_CATALOG.json` | Canonical E001–E160 identified inventory | Exhaustive list of every future unknown event |
| `UNIVERSAL_EVENTUALITY_REGISTRY.json` | Catalog-linked mappings, TGA, dependencies, tests and coverage | Runtime execution evidence |
| `EVENT_SCHEMA.json` | Shape of one durable event occurrence | Canonical inventory schema |
| `MODULE_13_EVENT_CATALOG.json` | Module 13 adapter-local M13-TECT identifiers | Canonical E-codes |
| Rust `assurance::registry` | Typed IDs, mapping contracts, coverage and fail-closed dispatch | Domain handlers for all 160 events |
| Rust CNF classifier / EventJournal | E001–E020 candidate classification and candidate journaling | TECT-X authorization or CampaignEvidenceRegistry resolution |
| ResearchEventStore | Durable event occurrence records | Independent reproduction authority |
| CampaignEvidenceRegistry | Independent-reproduction artifacts and claim dependencies | General event occurrence store |
| TECT-X | Claim/evidence governance and authorized state transitions | Event classifier |

Local event identifiers must not be silently promoted to E001–E160. A mapping requires an explicit reviewed relation and supporting evidence.

## 4. Target event architecture and lifecycle

```text
Input / research operation
  -> detect event candidate
  -> resolve canonical identity (or UNCLASSIFIED)
  -> Rust classification and precondition checks
  -> verified mapping / dispatch gate
  -> handler or controlled safe response
  -> append durable occurrence and evidence references
  -> resolve required evidence and reproduction dependencies
  -> TECT-X authorization
  -> recovery, governed disposition, and closure
```

The candidate classifier may report a candidate but must not claim durable persistence, evidence resolution, authorization, or promotion.

Required normal lifecycle vocabulary:

`CREATED -> INPUT_VALIDATED -> EXECUTING -> OUTCOME_CAPTURED -> INDEPENDENTLY_VERIFIED -> INDEPENDENTLY_REPRODUCED -> GOVERNED -> CLOSED`

Explicit exception dispositions include `INVALID`, `ERROR`, `TIMEOUT`, `CANCELLED`, `INTERRUPTED`, `RESOURCE_LIMIT`, `UNVERIFIED`, `QUARANTINED`, `DISPUTED`, `BLOCKED`, `RECOVERY_REQUIRED`, and `INCONCLUSIVE`. A particular component may implement a documented subset; it must not imply unsupported transitions. Failed and inconclusive operations remain durable terminal or recoverable outcomes.

## 5. Six-dimensional coverage contract

For each applicable event and each dimension, record one of `NOT_IMPLEMENTED`, `NOT_TESTED`, `PASS`, `FAIL`, `BLOCKED`, or justified `NOT_APPLICABLE`.

| Dimension | Acceptance evidence |
|---|---|
| Detection | Executable test proves trigger detection and relevant non-detection boundary |
| Classification | Exact canonical ID or explicit UNCLASSIFIED outcome, including unknown-ID tests |
| Handling | Verified handler/controlled response, precondition and safe failure tests |
| Evidence persistence | Durable append, digest binding, read-back and corruption/partial-write tests |
| Recovery | Fault injection, retry/idempotency, restart/replay and preservation of prior records |
| Governance | TECT-X authorization/denial and prohibited-transition tests |

Coverage is not inferred from documentation or registry presence. Report each dimension's numerator and denominator, exclusions and justifications. The conservative aggregate specified by the registry implementation is:

`C_Ω = C_detection × C_classification × C_handling × C_recovery`

Evidence persistence and governance must still be reported separately; the product must not conceal a zero or unmeasured dimension. Do not calculate a numeric aggregate when denominators or applicability mappings are not established.

## 6. Implemented foundation versus outstanding work

### Established in PR #1021

- Canonical E001–E160 inventory and catalog-linked registry.
- JSON Schema contracts and initial validator.
- Rust typed registry contracts, ID validation, mapping requirements, fail-closed dispatch and six-dimension accounting.
- CI workflow definitions for registry and Rust assurance.
- E001–E020 CNF classifier emitting digest-bound candidates and focused regression tests.

PR #1021 was merged, but its own description explicitly left exact-head verification outstanding at the then-current code-bearing head. Merge status is not a substitute for checking workflow evidence.

### Subsequent lifecycle work

- E001–E020 Rust EventJournal bridge provides append-only candidate lifecycle records and rejects forged assessments, invalid provenance and corrupt histories.
- Module 13 TECT lifecycle work has scoped local event IDs and authorization/replay safeguards, but does not make those local IDs canonical E-codes.
- Module 14.5 adds bounded replay execution and receipt persistence through ResearchEventStore. It is not a hostile-code sandbox and does not itself authorize claim transitions.

### Registry hardening in PR #1045

- Actual Draft 2020-12 schema meta-validation and instance validation.
- Canonical ID order/uniqueness, catalog/schema linkage and dependency reference checks.
- Fail-closed mapping and coverage promotion rules.
- Coverage regression tests and documentation reconciliation.
- Workflow dependency installation for `jsonschema`.

A later exact-head run exposed a registry schema defect: the registry instance's root `$schema` field was rejected by `additionalProperties: false`. The schema was corrected to permit the exact registry schema reference. The repair commit is `9643ee541200df1afe6a4ccb660497ab9cce4427`. The corrected exact-head workflow was observed running, not completed, at the last inspection.

## 7. Current inventory disposition

At the last inspected register snapshot:

| Measure | Recorded value |
|---|---:|
| Canonical events | 160 |
| PARTIALLY_MAPPED | 20 |
| UNMAPPED | 140 |
| VERIFIED | 0 |
| PASS coverage cells | 0 / 960 |
| TGA assessments NOT_ASSESSED | 160 |

These are registry metadata states. They do not establish that no relevant code exists elsewhere. They do establish that the registry does not yet support verified coverage claims for these events.

## 8. Practical acceptance assignments

| ID | Task | Required evidence |
|---|---|---|
| A | Validate exact canonical IDs and catalog fields | Schema + validator output at exact SHA |
| B | Reject unknown IDs | Rust negative regression test |
| C | Block unmapped/unverified dispatch | Rust fail-closed test |
| D | Exercise E001–E020 classification | CNF positive, malformed, boundary and digest tests |
| E | Bind candidates to exact input bytes | Recomputed digest and substitution tests |
| F | Persist event evidence | ResearchEventStore append/read-back and corruption tests |
| G | Resolve reproduction evidence | CampaignEvidenceRegistry record and dependency checks |
| H | Exercise TECT-X authorization | Allowed/denied transition tests and audit records |
| I | Inject interruption and recovery faults | Recovery report; original and recovery events retained |
| J | Reproduce from clean environment | Independent exact-SHA record and environment manifest |

## 9. Failure and recovery obligations

The test plan must include malformed IDs and payloads, digest mismatch, stale source commit, missing mapping, missing handler, invalid evidence references, invalid certificates, timeouts, cancellation, resource exhaustion, dependency/environment failure, partial append, storage corruption, restart, duplicate/concurrent retries, conflicting retries, stale workflow evidence, cross-language disagreement, unauthorized transition, schema migration, supersession and archival/revalidation.

Recovery must append a new linked record; it must not rewrite the original failure. Contradictory outputs are preserved and quarantined pending adjudication. Unknown events must create an explicit unclassified/investigation record rather than being silently ignored.

## 10. Verification status at this record

- Registry schema/validator repair: IMPLEMENTED.
- Rust typed registry and E001–E020 classifier foundations: IMPLEMENTED as scoped components.
- E001–E020 full durable, evidence-resolved, governed lifecycle: NOT ESTABLISHED.
- Exact-head CI for repair SHA `9643ee541200df1afe6a4ccb660497ab9cce4427`: PENDING at last inspection; registry and Rust assurance jobs were in progress.
- Push-triggered `ci.yml` and `curriculum-evidence.yml` at that SHA: reported FAILURE with empty job listings in the connector response; root cause UNKNOWN, not attributed or dismissed.
- Independent clean-room reproduction of this module: NOT PERFORMED.
- Lean formal refinement of the runtime lifecycle: NOT PROVED.
- P=NP or P≠NP conclusion: NONE.

Do not transfer an earlier passing result to a later SHA. Inspect actual job steps and logs for each exact-head run.

## 11. TGA-Ω gap assessment

| Gap class | Current finding | Next evidence-producing transformation |
|---|---|---|
| Structural | Generic registry contracts exist; 160 domain handlers are not established | Complete E001–E020 vertical slice before scaling |
| Connectivity | Candidate journaling, ResearchEventStore, CampaignEvidenceRegistry and TECT-X are distinct gates | Add explicit resolvers/adapters and failure tests |
| Evidence | Candidate digest references do not prove complete evidence resolution | Persist/read back and resolve exact evidence references |
| Transition/recovery | Partial lifecycle and replay foundations exist; full interruption/restart semantics remain open | Fault-injection and append-only recovery tests |
| Verification | Exact-head checks pending; independent reproduction and formal refinement absent | Run hosted checks, inspect logs, reproduce cleanly |
| Governance | TECT-X integration exists in scoped work; all event classes are not governed | Test authorized and denied transitions with exact provenance |

No numerical gap score is assigned: event applicability, dimension denominators and calibration weights have not been established. The priority is the E001–E020 durable vertical slice because it exercises the complete chain without prematurely claiming universal coverage.

## 12. Cumulative learning record

- **Work items:** PR #1021 (merged registry foundation), PR #1045 (registry hardening and Module 14.5 replay work).
- **Observed failure:** initial registry validator did not execute JSON Schema validation; later schema instance mismatch rejected the declared root `$schema` property.
- **Root cause:** validator implementation did not fully enforce declared schema contracts; schema's strict additional-property rule omitted a legitimate metadata field.
- **Rejected approach:** removing strict schema validation or ignoring the field. Correct repair was to explicitly constrain the permitted property.
- **Corrective work:** Draft 2020-12 validation, schema linkage and integrity checks, fail-closed promotion constraints, workflow dependency installation, schema metadata correction.
- **Negative evidence:** earlier registry workflow failed due missing `jsonschema`; next exact-head run failed due schema mismatch; the repair run was still in progress at last inspection.
- **Independent reproduction:** NOT PERFORMED.
- **Residual risks:** domain handler coverage, full event persistence, CampaignEvidenceRegistry resolution, TECT-X governance across event types, recovery fault injection, independent reproduction, formal refinement and exact-head CI.
- **Reusable lesson:** schema declarations, schema validators, runtime contracts and evidence authorities are separate assurance layers; each must be tested and none can stand in for the others.
- **Governance:** IN PROGRESS.

## 13. Next action

Finish exact-head CI and inspect failures at `9643ee541200df1afe6a4ccb660497ab9cce4427`. Then close the E001–E020 vertical slice by resolving the Rust EventJournal candidate into authoritative ResearchEventStore evidence, resolving reproduction only through CampaignEvidenceRegistry, and requiring TECT-X authorization before governed transitions. Add interruption, partial-write, concurrency, stale-provenance and restart/replay fault injection. Only then update per-event coverage from NOT_IMPLEMENTED/NOT_TESTED based on exact-SHA evidence.
