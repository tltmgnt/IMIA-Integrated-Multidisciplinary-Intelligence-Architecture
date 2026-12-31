# Failure injection and adversarial test plan

Run fault injection only in isolated bounded CI/test environments. Preserve seed, input digest, tool versions, logs and minimized reproducer. Never inject faults into production evidence stores.

Test families: (1) malformed/truncated CNF, count mismatches, invalid literals, empty clauses, tautologies, huge dimensions and integer boundaries; (2) digest mismatch, swapped/mutated artifacts, missing bytes, inaccessible URI, traversal, symlink race and duplicate IDs; (3) missing solver, crash, signal, timeout, memory limit, empty/malformed/conflicting output and exit-code inconsistency; (4) valid/invalid/incomplete/duplicate/contradictory/out-of-range SAT assignments and wrong formula digest; (5) missing, malformed, truncated, wrong-formula, invalid-inference, unsupported UNSAT certificates and checker crash; (6) Rust/C++ disagreement, fixture drift, Lean compile failure, incomplete theorem and semantic mismatch; (7) missing provenance, changed environment/dependencies, seed and replay divergence, non-independent replay; (8) queued/failed/cancelled/skipped/stale CI, missing checks and workflow permission escalation; (9) fuzzing, resource exhaustion, overflow, secret redaction, malicious contribution and dependency compromise; (10) restart, partial write, storage outage/quota, duplicate submission, concurrent update, corruption, migration and failed recovery.

For each injected event assert correct ID/classification, no success on failed preconditions, durable raw diagnostics or explicit evidence-loss event, exact identity, idempotent recovery or linked new attempt, governance block on claim promotion and a regression test for each defect.

Until an UNSAT certificate checker exists, missing or unsupported certificates must remain UNVERIFIED/BLOCKED, never VERIFIED_UNSAT. A test that passes unexpectedly may indicate an inadequate oracle and requires review.


## Module 13 TECT lifecycle failure injection

| Test ID | Injected condition | Expected behavior | Evidence/status |
|---|---|---|---|
| FIM13-01 | No ApprovalRegistry or approval ID | Reject; append TECT_X_TRANSITION_REJECTED; preserve prior state | Test authored; exact-head run pending |
| FIM13-02 | Approval request digest does not bind exact session/claim/action/evidence/commit | Approval mismatch; reject and preserve attempt | ApprovalRegistry request binding covered in code; dedicated mutation test pending |
| FIM13-03 | Approval already consumed, revoked, expired, or signature invalid | Reject; do not apply transition | Existing ApprovalRegistry unit tests cover lifecycle/recovery; integrated TECT cases pending |
| FIM13-04 | Registry evidence content or claim statement changes after review | Reject transition or replay; preserve original event | Registry-drift test authored; exact-head run pending |
| FIM13-05 | REPRODUCED references missing/invalid campaign or non-independent run | Reject; remain at prior state | Campaign registry fixture test authored; exact-head run pending |
| FIM13-06 | Concurrent writer advances event-store head after preflight | Stale append fails; wrapper records rejection against fresh head if storage remains available | Interleaving-writer test authored; exact-head run pending |
| FIM13-07 | Invalid lifecycle action | Reject before approval consumption; append rejection record | Test authored; exact-head run pending |
| FIM13-08 | Crash after approval consumption but before event append | Approval remains consumed; no false TECT transition; require reconciliation | NOT TESTED |
| FIM13-09 | Event store unavailable/corrupt while recording a rejection | Fail closed and return persistence error; do not claim durable rejection evidence | NOT TESTED |
| FIM13-10 | Approval recovery snapshot HMAC/audit chain tampered | ApprovalRegistry recovery rejects snapshot | Existing ApprovalRegistry tests; exact-head workflow pending |

A failed injection is retained as a counterexample. Do not update the corresponding row to PASS until the exact-head test and artifact are available.

| FIM13-11 | Crash after authorization intent append, before approval consumption | Retry only if approval remains ISSUED and request plus snapshot are identical | Recovery/resume path pending |
| FIM13-12 | Crash after approval consumption, before final transition append | Preserve consumed approval and rejection event; replay must block for manual reconciliation | Test authored; exact-head CI pending |
| FIM13-13 | Historical ApprovalRegistry snapshot is altered or signed by an untrusted key | Host trust-root restoration rejects the snapshot | Existing ApprovalRegistry recovery validation plus Module 13 replay; exact-head CI pending |

| FIM13-14 | Restart with a durable intent and still-ISSUED approval | Restore signed approval state from session and resume the exact request once | Test authored; exact-head workflow pending |
| FIM13-15 | Restart with a durable intent and terminal/consumed approval | Refuse reuse; require manual review and new approval | Test authored; exact-head workflow pending |

| FIM13-16 | Proposal references unknown/duplicate claim or invalid registry | Append TECT_X_CLAIM_PROPOSAL_REJECTED; do not create a claim projection | Negative proposal persistence test authored; exact-head CI pending |
| FIM13-17 | Runtime event type is missing from local Module 13 event-ID map | Reject append; do not silently invent a scope ID | Mapping/catalog equality validator; exact-head CI pending |
| FIM13-18 | Emitted event metadata violates EVENT_SCHEMA | Test fails; event record cannot be accepted as schema-conformant | Per-record schema validation authored; exact-head CI pending |

| FIM13-19 | Tamper ApprovalRegistry audit chain before transition authorization | Reject before intent/consumption and append a TECT rejection record | Test authored; exact-head workflow pending |
| FIM13-20 | Proposal omits or malforms exact commit SHA | Reject proposal and persist negative result with commit_sha=null | Test authored; exact-head workflow pending |

| FIM13-21 | Campaign reproduction record is valid but references a different input digest | Reject REPRODUCED transition and retain rejection event; keep prior TECT state | Test authored; exact-head workflow pending |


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

## ResearchOS vertical action recovery injections

| ID | Injection | Required result | Test reference / status |
|---|---|---|---|
| RVO-FI-01 | Two adapter failures with different exception classes | Distinct intent/outcome identities, stable key, monotonic attempts | `test_repeated_action_failures_have_distinct_attempts_and_stable_idempotency_key`; exact-head pending |
| RVO-FI-02 | Hard process interruption after intent | Preserve intent; restart under new attempt; no fabricated outcome | `test_process_interrupt_after_intent_is_recovered_as_new_attempt`; exact-head pending |
| RVO-FI-03 | Non-mapping adapter result | Durable uncertain outcome and safe retry | `test_malformed_adapter_result_is_durable_uncertain_outcome_and_retryable`; exact-head pending |
| RVO-FI-04 | Duplicate attempt number | Block before adapter call | `test_duplicate_attempt_number_in_verified_event_history_blocks_retry`; exact-head pending |
| RVO-FI-05 | Outcome/intent identity mismatch | Block before adapter call | `test_outcome_identity_mismatch_blocks_retry`; exact-head pending |
| RVO-FI-06 | Tampered event-store row | Integrity failure; no adapter call | `test_corrupt_event_store_quarantines_restart_before_adapter_call`; exact-head pending |

The component overlay also identifies unavailable adapter idempotency and unclassified runtime events as NOT_IMPLEMENTED. A missing handler is not counted as a passing injection.

| RVO-FI-07 | Mutate the persisted idempotency key across attempts | Block before adapter call; preserve both records | `test_idempotency_key_drift_in_attempt_history_blocks_adapter`; exact-head pending |

| RVO-FI-08 | Resume pre-attempt-number legacy intent/outcome records | Interpret exact legacy pair as attempt 1 and continue with attempt 2 without rewriting history | `test_legacy_intent_and_uncertain_outcome_resume_as_next_attempt`; exact-head pending |
