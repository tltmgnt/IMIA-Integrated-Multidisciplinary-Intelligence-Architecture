# Eventuality coverage requirements

Measure detection, classification, handling, evidence persistence, recovery and governance independently. An event is not covered because it appears in Markdown or JSON.

For each dimension d: C_d = passing applicable event tests / applicable events. Report numerator, denominator, exclusions and rationale. A conservative aggregate is CΩ = C_detection × C_classification × C_handling × C_recovery, but publish every factor so a weak factor cannot be hidden. Report evidence and governance coverage separately.

Coverage ledger fields: event_id, applicability, implementation reference, test reference, last tested commit, detection/classification/handling/evidence/recovery/governance statuses, residual gap, owner and review date. Allowed statuses: NOT_IMPLEMENTED, NOT_TESTED, PASS, FAIL, BLOCKED, NOT_APPLICABLE with rationale. Unknown is not PASS.

Critical events require 100% applicable implementation, positive/negative tests, evidence capture and recovery/terminal-path tests before merge. Any failed critical event blocks acceptance. A documentation-only entry never counts as executable coverage.

After each repair, recompute TGA-Ω structural, connectivity, evidence, transition and verification gaps. A code addition closes a gap only after its test and evidence pass at the exact head commit.


## Executable coverage reference

The Rust assurance module provides a typed coverage ledger with independent detection, classification, handling, evidence, recovery, and governance statuses. A PASS requires an implementation reference, test reference, and exact 40-character tested commit. A NOT_APPLICABLE event requires an exclusion reason and all six dimensions marked NOT_APPLICABLE. Applicable events cannot silently exclude individual dimensions. The aggregate product is reported only when all four core denominators are nonzero; every component fraction remains authoritative.

The Rust API is a coverage-accounting primitive, not a populated 160-event coverage report. Until event-specific implementation/test references are recorded and exact-head checks pass, inventory entries remain NOT_TESTED or NOT_IMPLEMENTED.


## Module 13 coverage disposition

The M13-11 through M13-18 integration rows are tracked separately from the 160 canonical event catalog. A TECT event emitted as `UNCLASSIFIED` does not become canonical E001–E160 coverage. Count a dimension only after an exact-head test demonstrates detection, classification, handling, evidence persistence, recovery/terminal behavior, and governance for that row. At present all M13 dimensions are NOT_TESTED or NOT_IMPLEMENTED; no numerator is claimed.


### Module 13 local-catalog coverage accounting

Scope denominator: six local event types, M13-TECT-001 through M13-TECT-006. The latest exact-head focused workflow has not completed, so no executable coverage PASS is currently counted.

| Dimension | PASS numerator / denominator | NOT_TESTED | Exclusion / reason |
|---|---:|---:|---|
| Detection | 0 / 6 | 6 / 6 | Event triggers are specified; exact-head tests pending |
| Classification | 0 / 6 canonical | 6 / 6 | Six local scope IDs are mapped in code/catalog, but canonical E001–E160 mapping remains UNCLASSIFIED pending taxonomy review |
| Handling | 0 / 6 | 6 / 6 | Handlers and rejection paths are implemented; exact-head tests pending |
| Evidence persistence | 0 / 6 | 6 / 6 | Schema projections, digests, approvals and references are implemented; schema/test workflow pending |
| Recovery | 0 / 6 | 6 / 6 | Issued-intent resume and terminal-approval block are implemented; exact-head failure-injection pending |
| Governance | 0 / 6 | 6 / 6 | ApprovalRegistry and host trust boundary integrated; exact-head adversarial tests pending |

These are test-backed coverage counts, not implementation counts. Do not calculate a positive `C_Ω` or claim full six-dimensional coverage until the exact-head workflow and independent reproduction gates pass. The canonical catalog remains E001–E160; local IDs are excluded from canonical coverage denominators.


## GTP-01 component-specific eventuality overlay

GTP-01 adds a local overlay at `research/general-theorem/EVENTUALITY_CATALOG.json`
with schema `EVENTUALITY_CATALOG.schema.json`. It identifies 23 theorem-contract
event classes, including malformed inputs, identity collisions, digest failures,
dependency cycles, challenged assumptions, stale evidence, timeout/cancellation,
resource exhaustion, partial persistence, replay, migration, concurrency,
cross-language disagreement, stale CI, and an explicit unknown-event route.

These are component-local `event_scope_id` values. They are deliberately NOT
mapped to canonical E001–E160: each retains `canonical_event_id=UNCLASSIFIED`,
`classification_status=UNCLASSIFIED`, and `investigation_required=true` until
the canonical taxonomy authority reviews the mapping. This prevents local
catalog presence from inflating canonical event coverage.

The validator `scripts/validate_gtp_eventualities.py` checks the Draft 2020-12
schema, uniqueness, required operational fields, test-reference existence,
unknown-event handling, and the prohibition on PASS without implementation
reference and exact tested commit. CI invokes this validator and pytest covers
its negative cases.

All six coverage dimensions for all 23 local events remain NOT_TESTED. The
catalog validator tests inventory integrity; it does not prove that individual
runtime handlers, event persistence, recovery, or governance paths work.
The Rust `assurance::eventuality::EventJournal` remains the existing lifecycle
and append-only journal primitive. A direct GTP Python-to-Rust event-emission
adapter and exact-head fault-injection/replay tests remain open work.

## ResearchOS vertical workflow overlay

The local scope is RVO-001–RVO-010 in `RESEARCHOS_VERTICAL_WORKFLOW_EVENTUALITY.json`; these are not canonical E001–E160 assignments. Until taxonomy review, classification coverage remains NOT_IMPLEMENTED. The first seven event classes plus RVO-010 legacy-history recovery have runtime handling paths, but their six-dimensional executable coverage remains NOT_TESTED until exact-head acceptance completes. RVO-008 (enforced adapter capability contract) and RVO-009 (runtime unknown-event classification/recording) remain NOT_IMPLEMENTED.

| Dimension | PASS | NOT_TESTED | NOT_IMPLEMENTED | Denominator |
|---|---:|---:|---:|---:|
| Detection | 0 | 8 | 2 | 10 |
| Classification | 0 | 0 | 10 | 10 |
| Handling | 0 | 8 | 2 | 10 |
| Evidence | 0 | 8 | 2 | 10 |
| Recovery | 0 | 8 | 2 | 10 |
| Governance | 0 | 8 | 2 | 10 |

No positive CΩ is claimed. These are conservative catalog dispositions, not a declaration that the first seven are already accepted. The schema-validation test checks inventory shape only; runtime tests must still pass at the exact PR head. Canonical event coverage is unchanged.
