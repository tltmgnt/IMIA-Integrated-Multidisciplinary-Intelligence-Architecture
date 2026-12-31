# Eventuality acceptance test specification

## Gate A — catalog integrity

- Parse EVENTUALITY_CATALOG.json and EVENTUALITY_CATALOG.schema.json.
- Run the eventuality-catalog-validation workflow on the exact head commit.
- Assert schema ID and exactly 160 unique IDs E001–E160.
- Assert every event includes domain, trigger, precondition, response, proposed transition, evidence, failure response, recovery and terminal disposition.
- Validate emitted event records against EVENT_SCHEMA.json using a Draft 2020-12 validator.
- Reject duplicate/unknown IDs, missing fields and unknown dispositions.

## Gate B — lifecycle safety

- Reject solver SAT to VERIFIED_SAT without independently checked witness.
- Reject solver UNSAT to VERIFIED_UNSAT without supported certificate checked against exact CNF.
- Reject stale workflow evidence as current-head PASS.
- Reject claim promotion from CI, finite benchmark results or unverified solver output.
- Reject illegal transitions and preserve attempted transition as an event.
- Permit terminal ERROR, TIMEOUT, CANCELLED, INVALID, UNVERIFIED and INCONCLUSIVE without false success.

## Gate C — event behavior

For every implemented critical event, test detection, classification, handling, evidence persistence and recovery/terminal path. Include positive, negative, malformed, boundary and adversarial fixtures. Assert raw artifacts and exact commit/input identities remain linked.

## Gate D — cross-component behavior

- Rust event registry/controller rejects invalid transitions.
- C++ witness verifier remains independently built and does not depend on Rust internals.
- Lean obligations cover explicitly stated transition invariants; compilation alone is not implementation correspondence.
- CampaignEvidenceRegistry remains authoritative for independent reproduction and claim dependencies.

## Gate E — exact-head CI and governance

Run all required checks on exact PR head. Any new commit makes previous head checks stale. Failed critical checks block merge and claim promotion. Append workflow run IDs, job conclusions and commit SHA to continuity evidence. Keep PR draft until gates pass and interface review is complete.

Current status: canonical specification files are present and Rust lifecycle primitives are under implementation. Catalog/document/schema presence is not full per-event executable coverage. No event is PASS until implementation and test references exist at an exact commit. UNSAT certificate verification remains an open structural gap.


## Gate F — Rust lifecycle and durable event journal

- Run \`cargo test --manifest-path assurance/Cargo.toml --locked\`.
- Reject illegal lifecycle transitions and records whose from/to states disagree.
- Require exact input digest and evidence references before \`INDEPENDENTLY_VERIFIED\`.
- Require a \`campaign-evidence:\` reference before \`INDEPENDENTLY_REPRODUCED\`; do not replace CampaignEvidenceRegistry.
- Reject acceptance of unclassified events and accepted closure without verified evidence plus explicit ACCEPT governance.
- Verify append-only sequence continuity, duplicate-record rejection, restart replay, and fail-closed handling of truncated records.
- Verify event coverage counts only PASS and requires implementation/test references plus the exact tested commit. Every NOT_APPLICABLE exclusion requires a reason.

The Rust event journal is an append-only local assurance record with durability and fail-closed parsing; it is not a cryptographic tamper-proof archive. The existing ResearchEventStore and governance authorities retain their distinct roles.

## Current implementation status

The Rust lifecycle/event journal and coverage primitives are initial executable controls. The 160-event catalog has not thereby become fully implemented or tested. Per-event detection/handling/recovery mappings, cross-language event conformance, full fault-injection coverage, formal Lean transition proofs, and independent reproduction remain NOT TESTED or NOT IMPLEMENTED until exact evidence is attached.


## Gate G — Lean lifecycle specification

- Build the aggregate \`IMIA\` Lean target, which imports \`IMIA.Assurance.EventualityLifecycle\`.
- Check \`acceptance_guard_sound\`: acceptance implies GOVERNED state, verified evidence, independent reproduction, and explicit authorization.
- Check \`no_direct_created_acceptance\`: no direct CREATED-to-CLOSED_ACCEPTED transition exists in the declared relation.
- Check \`exception_is_not_successful_terminal\`: exception states cannot be treated as successful terminal states.
- Treat these as formal properties of the Lean specification only. Implementation correspondence with Rust, the event schema, and runtime governance remains a separate proof/validation obligation.


## Gate H — Module 13 TECT lifecycle integration

- Require the existing ApprovalRegistry for every durable TECT state transition; verify request digest, host authorization result, approver/requester separation, one-time consumption, signature and audit chain.
- Bind approval to session, claim, action, requester, rationale digest, evidence IDs, review request, reproduction record, registry snapshot digest, and exact commit SHA.
- Verify replay only succeeds with a valid restored ApprovalRegistry and matching CampaignEvidenceRegistry snapshot.
- Reject evidence/claim/review mismatches, changed claim statements, changed evidence digests, and changed registry snapshots.
- Require REPRODUCED to resolve to a valid CampaignExecutionRecord in CampaignEvidenceRegistry; verify independent implementation/operator/environment and matching output/evidence.
- Verify every rejected semantic transition appends a durable rejection event without applying the requested state.
- Verify concurrent writer conflict does not overwrite a newer event-store head.
- Inject crash after approval consumption but before event append; demonstrate reconciliation and prohibit approval reuse.
- Validate TECT event payload audit fields against EVENT_SCHEMA.json. TECT event types without canonical E001–E160 mappings must remain explicitly UNCLASSIFIED and trigger taxonomy investigation.
- Keep exact-head pytest/Ruff and all existing registry/approval/event-store regressions required. Independent exact-SHA reproduction and formal refinement proof remain separate gates.

- Verify a durable authorization-intent event exists before one-time approval consumption.
- Verify restart with an ISSUED approval resumes only when the full request and historical registry snapshot match.
- Verify a CONSUMED approval without a final TECT transition blocks replay and cannot be reused.
- Verify historical ApprovalRegistry snapshots are restored and checked against the host-held signing key and approver authorization callback.
- Inject append failure after approval consumption; preserve both the authorization intent and rejection event, and require manual recovery.

- Validate `MODULE_13_EVENT_CATALOG.json` against its schema and assert one-to-one agreement with executable `EVENT_SCOPE_IDS`.
- Validate each emitted TECT `event_record` projection against `EVENT_SCHEMA.json`, including timestamps, exact commit SHA/null policy, local scope ID, and explicit canonical UNCLASSIFIED disposition.
- Verify rejected proposals and rejected transitions are persisted under their distinct local event IDs and do not mutate the TECT projection.

- For governed transitions, verify the evidence-review request resolves exactly one prior candidate-only CNF input assessment; persist its assessment ID and exact input digest and revalidate them during replay.

- Verify ApprovalRegistry audit-chain integrity before authorization intent creation; tampering must block authorization and preserve a rejection record.
- Verify a proposal without an exact lowercase 40-character commit SHA is rejected and durably recorded rather than accepted with null provenance.

- Verify independent campaign reproduction is bound to the same exact input SHA-256 as the candidate-only assessment, not merely the same claim and evidence IDs.

- Verify the independent ReproductionArtifact itself carries the same input digest as its CampaignExecutionRecord configuration and the reviewed candidate-only assessment.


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

## ResearchOS vertical workflow acceptance gate

Validate `RESEARCHOS_VERTICAL_WORKFLOW_EVENTUALITY.json` against its local schema and assert RVO-001–RVO-010 are unique, test references exist, and no dimension is marked PASS without an implementation reference and exact tested commit. Keep local identifiers UNCLASSIFIED until canonical taxonomy review.

Focused tests must cover: repeated distinct adapter failures; stable idempotency key; completion attempt binding; hard interruption after intent; malformed adapter output; malformed/duplicate/gapped attempt ledger; orphan or mismatched outcome identity; corrupt ResearchEventStore; legacy attempt-record migration; idempotency-key drift; authorization revalidation; and no adapter call after a blocked recovery. Run Ruff, focused pytest, and the full suite. A passing catalog validator alone is not event implementation coverage.
