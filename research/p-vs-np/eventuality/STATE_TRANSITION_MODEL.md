# Experiment state-transition model

| State | Entry condition | Allowed next states |
|---|---|---|
| CREATED | Unique experiment identity and initial record | INPUT_VALIDATED, INVALID, CANCELLED |
| INPUT_VALIDATED | CNF, manifest, digests and formula metrics agree | EXECUTING, INVALID |
| EXECUTING | Solver and resource envelope initialized | OUTCOME_CAPTURED, ERROR, TIMEOUT, CANCELLED, INTERRUPTED, RESOURCE_LIMIT |
| OUTCOME_CAPTURED | Raw outcome, exit code, timeout and artifacts captured | INDEPENDENTLY_VERIFIED, UNVERIFIED, QUARANTINED, INCONCLUSIVE |
| INDEPENDENTLY_VERIFIED | SAT witness or supported UNSAT certificate checked against exact input | INDEPENDENTLY_REPRODUCED, GOVERNED, DISPUTED |
| INDEPENDENTLY_REPRODUCED | Declared independent replay completed and compared | GOVERNED, DISPUTED, FURTHER_TESTING |
| GOVERNED | TECT-X decision and claim-scope assessment recorded | CLOSED_ACCEPTED, CLOSED_REJECTED, CLOSED_INCONCLUSIVE, SUPERSEDED, ARCHIVED |

Exception states: INVALID, ERROR, TIMEOUT, CANCELLED, INTERRUPTED, RESOURCE_LIMIT, UNVERIFIED, QUARANTINED, DISPUTED, BLOCKED, RECOVERY_REQUIRED, FURTHER_TESTING. These are not success states. A failed run may terminate without pretending it reached verification.

## Transition guards

1. Every transition has a named event, precondition, actor/component and policy version.
2. Evidence promotion requires exact input digest, artifact references and verification status.
3. VERIFIED_SAT requires an independently checked satisfying assignment against the exact CNF.
4. VERIFIED_UNSAT requires a supported proof certificate independently checked against the exact CNF.
5. Independent reproduction uses the existing CampaignEvidenceRegistry; this model creates no parallel authority.
6. GOVERNED requires claim scope, assumptions, limitations and TECT-X disposition.
7. No finite instance, benchmark, CI result or software test promotes unrestricted P vs NP claims.
8. Changes to input, normalizer, solver/checker, schema, dependencies or relevant commit invalidate dependent evidence until revalidated.

## Safety properties

- No solver-reported SAT directly to VERIFIED_SAT without witness checking.
- No solver-reported UNSAT directly to VERIFIED_UNSAT without certificate checking.
- No CI_PASS to theorem-proved transition.
- No stale commit checks accepted as current-head evidence.
- No missing evidence promoted to accepted claim.
- Every exception path has a durable terminal record or explicit recovery state.

Audit each transition with event ID, from/to states, guard result, policy version, actor, evidence references, commit SHA and timestamp. Reject illegal transitions; never silently coerce them.


## Executable implementation boundary (PR #983)

The Rust assurance crate exposes \`assurance::eventuality\` for typed event records, lifecycle guards, local append-only journal persistence, and six-dimension coverage accounting. The journal starts with a \`CREATED\` record, requires contiguous legal state transitions, rejects duplicate record IDs, serializes appenders with a create-new lock file, and fails closed on malformed/truncated history. A stale lock after process termination is a recovery-required condition; do not delete or rewrite historical records without an explicit recovery procedure.

The journal is durable append-only storage at its API boundary, not a cryptographic hash chain or tamper-proof archive. The existing \`ResearchEventStore\` remains the durable research-session event store, \`CampaignEvidenceRegistry\` remains authoritative for independent reproduction, and TECT-X remains authoritative for claim governance. The Rust primitives do not yet implement all 160 event handlers or prove correspondence to this state model.


## Module 13 TECT-X durable transition authority

The TECT controller projection is reconstructed from the verified ResearchEventStore session history. A durable TECT transition is accepted only after a one-time approval from the existing ApprovalRegistry is consumed. The approval digest binds session, claim, action, requester, rationale digest, evidence IDs, review request, reproduction reference, CampaignEvidenceRegistry snapshot digest, and exact commit SHA. The approver is host-authorized by the ApprovalRegistry callback and must differ from the requester.

For SUPPORTED and REPRODUCED, the session must also contain exactly one prior matching evidence-review request. The claim statement, current registry snapshot, and evidence record digests must match the persisted review. REPRODUCED additionally requires a CampaignExecutionRecord that passes CampaignEvidenceRegistry.validate_campaign, including distinct implementation/operator/environment identities and matching primary/reproduction outputs.

A rejected transition attempt appends TECT_X_TRANSITION_REJECTED with FAILED verification and DEFER governance; it does not change the Controller projection. TECT event types without a canonical E001–E160 mapping are explicitly UNCLASSIFIED and require taxonomy investigation. Event persistence and approval consumption are separate transactions: a consumed approval with a failed event append requires reconciliation and must not be reused.

The resulting TECT status is a governed lifecycle decision only. It does not mutate ProofRegistry claim status, authorize evidence promotion, establish source authenticity, or prove a mathematical statement.


### Authorization intent sub-state

A transition request follows this durable sequence:

`VALIDATED → AUTHORIZATION_REQUESTED → APPROVAL_CONSUMED → TRANSITION_RECORDED`

- `AUTHORIZATION_REQUESTED` is appended before the one-time approval is consumed.
- If the process restarts while the approval remains ISSUED, the same request may resume only if the request digest and signed historical approval-registry snapshot still match.
- If approval consumption is denied, append `AUTHORIZATION_FAILED`; the TECT claim projection remains unchanged.
- If approval is CONSUMED but the final transition record is absent, replay enters RECOVERY_REQUIRED and blocks rather than inferring a transition.
- A successful final transition records the exact approval, approver, request digest, signed approval-registry recovery snapshot, prior state, proposed state, evidence references, and exact commit SHA.
- Rejected attempts remain in the event chain but never apply the requested state.

### Scope boundary

The Module 13 adapter governs the TECT claim lifecycle and durable authorization sub-state only. It is not the complete experiment execution lifecycle (CREATED, INPUT_VALIDATED, EXECUTING, OUTCOME_CAPTURED, INDEPENDENTLY_VERIFIED, INDEPENDENTLY_REPRODUCED, GOVERNED, CLOSED). Those experiment states and their cancellation/resource/timeout/interruption terminal paths remain separate integration work.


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

## ResearchOS action attempt substate

The host-governed vertical workflow uses an append-only action substate distinct from the theorem experiment lifecycle:

`AUTHORIZED → ACTION_INTENT_RECORDED(n) → {ACTION_COMPLETED(n), ACTION_OUTCOME_UNKNOWN(n), INTERRUPTED(n)}`

A retry is permitted only after verified history and fresh host authorization:

`ACTION_OUTCOME_UNKNOWN(n) | INTERRUPTED(n) → ACTION_INTENT_RECORDED(n+1)`

Guards: attempt numbers are contiguous and unique; each outcome identity must equal its intent identity; all attempts for one session/request/action retain the same deterministic idempotency key; completed records bind the successful attempt number. A malformed ledger or invalid event-store chain transitions to RECOVERY_REQUIRED/QUARANTINED and blocks adapter invocation. These records do not promote TECT claim status or scientific evidence.
