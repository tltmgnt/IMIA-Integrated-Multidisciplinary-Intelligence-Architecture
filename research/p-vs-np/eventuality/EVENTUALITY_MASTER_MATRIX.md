# IMIA Ω∞ Universal Eventuality and State Assurance Standard

**Version:** 1.0 proposal  
**Status:** Canonical identified-event inventory and assurance specification. The current universal registry records 0/160 verified mappings and 0/960 PASS coverage cells; per-event implementation coverage remains unestablished. The registry validator enforces JSON Schema and cross-register integrity, not runtime correctness.

## Governing invariant

For every applicable event, the system must detect, classify, durably record and govern it. No unclassified event, silent failure, unsupported evidence promotion or stale verification may pass an acceptance gate.

## Universal handling sequence

1. Detect event and capture source identity.
2. Evaluate preconditions and context completeness.
3. Classify using a stable event ID.
4. Capture raw evidence before destructive recovery.
5. Independently verify where required.
6. Request TECT-X governance decision.
7. Authorize or reject the state transition.
8. Append the event, outcome and learning to the continuity register.

Solver SAT is not verified SAT until its witness is checked against the exact formula. Solver UNSAT is not verified UNSAT without a supported, independently checked proof certificate. CI success is not a mathematical theorem. Execution is not reproduction. Reproduction is not claim acceptance.

## Initial 160-event catalog

### A. Input and formula integrity

| ID | Eventuality | Required response | Disposition |
|---|---|---|---|
| E001 | Valid CNF input | Parse and calculate canonical identity | CONTINUE |
| E002 | Empty formula | Apply defined empty-CNF semantics | VALIDATE |
| E003 | Empty clause | Recognize immediate contradiction | VERIFY |
| E004 | Zero variables | Validate formula semantics | CONTINUE |
| E005 | Zero clauses | Recognize trivially satisfiable formula | VERIFY |
| E006 | Duplicate literals | Apply declared normalization policy | RECORD |
| E007 | Duplicate clauses | Preserve or normalize consistently | RECORD |
| E008 | Tautological clause | Detect complementary literals | RECORD |
| E009 | Out-of-range variable | Reject malformed input | REJECT |
| E010 | Invalid literal encoding | Reject and preserve diagnostic | REJECT |
| E011 | Malformed DIMACS header | Reject | REJECT |
| E012 | Declared clause count mismatch | Reject | REJECT |
| E013 | Declared variable count mismatch | Reject or apply explicit normalization policy | REVIEW |
| E014 | Clause histogram mismatch | Reject manifest | REJECT |
| E015 | Variable clause literal count mismatch | Reject manifest | REJECT |
| E016 | Input digest mismatch | Reject identity binding | REJECT |
| E017 | Input changes after capture | Invalidate dependent evidence | REVERIFY |
| E018 | Equivalent formulas with different encodings | Record equivalence separately | REVIEW |
| E019 | Noncanonical serialization | Normalize without losing original bytes | RECORD |
| E020 | Unsupported encoding | Do not silently reinterpret | REJECT |

### B. Solver execution

| ID | Eventuality | Required response | Disposition |
|---|---|---|---|
| E021 | Solver starts normally | Record exact executable and arguments | CONTINUE |
| E022 | Solver unavailable | Record environment failure | ERROR |
| E023 | Solver crashes | Preserve exit code output and diagnostics | ERROR |
| E024 | Solver exits successfully with SAT | Capture reported result | VERIFY_WITNESS |
| E025 | Solver exits successfully with UNSAT | Capture reported result | VERIFY_CERTIFICATE |
| E026 | Solver reports UNKNOWN | Preserve reason and artifacts | INCONCLUSIVE |
| E027 | Solver exceeds time limit | Record timeout and partial output | TIMEOUT |
| E028 | Solver exceeds memory limit | Record resource termination | RESOURCE_LIMIT |
| E029 | Solver returns unexpected exit code | Apply solver-specific adapter rules | ERROR_OR_REVIEW |
| E030 | Exit code contradicts reported outcome | Flag inconsistency | REJECT |
| E031 | Timeout flag contradicts process record | Flag inconsistency | REJECT |
| E032 | Solver returns no output | Preserve empty-output artifact | ERROR_OR_REVIEW |
| E033 | Solver output is malformed | Preserve raw output and reject parsing | ERROR |
| E034 | Solver produces conflicting outputs | Quarantine result | REVIEW |
| E035 | Solver finishes after declared timeout | Record actual timing and policy violation | REVIEW |
| E036 | Solver is interrupted by user | Preserve partial execution | CANCELLED |
| E037 | Solver is externally terminated | Record termination source | INTERRUPTED |
| E038 | Solver runs with different configuration | Create distinct experiment identity | NEW_RUN |
| E039 | Solver binary differs from declared revision | Flag provenance failure | REJECT |
| E040 | Nondeterministic solver behavior | Preserve seeds and all outcomes | REPRODUCE |

### C. SAT witness verification

| ID | Eventuality | Required response | Disposition |
|---|---|---|---|
| E041 | Complete valid assignment | Check every clause against exact CNF | VERIFIED_SAT |
| E042 | Assignment violates a clause | Return counterexample clause | REJECT |
| E043 | Assignment omits a variable | Reject unless defined partial-witness policy safely extends it | REJECT_OR_REVIEW |
| E044 | Assignment contains duplicate variables | Reject malformed witness | REJECT |
| E045 | Assignment contains out-of-range variable | Reject | REJECT |
| E046 | Assignment contains contradictory values | Reject | REJECT |
| E047 | Assignment references wrong formula digest | Reject identity binding | REJECT |
| E048 | Assignment is valid for a different formula | Do not transfer verification | REJECT |
| E049 | Multiple satisfying assignments | Verify each independently | VERIFIED_SAT |
| E050 | Witness parser crashes | Preserve diagnostic | ERROR |
| E051 | Rust and C++ disagree on witness | Quarantine both results | RED_TEAM |
| E052 | Independent checker unavailable | Retain solver-reported SAT only | UNVERIFIED |

### D. UNSAT certificate verification

| ID | Eventuality | Required response | Disposition |
|---|---|---|---|
| E053 | Valid supported UNSAT certificate | Independently verify against exact CNF | VERIFIED_UNSAT |
| E054 | Certificate missing | Do not accept solver status as proof | UNVERIFIED |
| E055 | Certificate malformed | Reject and preserve artifact | REJECT |
| E056 | Certificate references nonexistent clause | Reject | REJECT |
| E057 | Certificate contains invalid inference | Reject | REJECT |
| E058 | Certificate is incomplete | Reject | REJECT |
| E059 | Certificate belongs to another formula | Reject digest binding | REJECT |
| E060 | Certificate checker crashes | Preserve diagnostics | ERROR |
| E061 | Certificate checker versions disagree | Quarantine result | REVIEW |
| E062 | Unsupported certificate format | Do not reinterpret | UNVERIFIED |
| E063 | Certificate passes one checker only | Require defined independent assurance policy | REVIEW |
| E064 | Certificate verifies but source provenance is missing | Separate proof validity from provenance | REVIEW |
| E065 | Certificate cannot be independently reproduced | Retain discrepancy | FURTHER_TESTING |

### E. Language and formal integration

| ID | Eventuality | Required response | Disposition |
|---|---|---|---|
| E066 | Rust build succeeds | Record exact toolchain | CONTINUE |
| E067 | Rust formatting fails | Apply minimal repair and regression test | REPAIR |
| E068 | Rust tests fail | Diagnose root cause | REPAIR |
| E069 | Clippy fails | Correct warnings or justify narrowly | REPAIR |
| E070 | C++ compilation fails | Preserve compiler output | REPAIR |
| E071 | C++ witness checker fails | Quarantine affected verification | REPAIR |
| E072 | Rust and C++ results disagree | Preserve both results and minimize counterexample | RED_TEAM |
| E073 | Lean compilation fails | Preserve proof obligation and diagnostics | REPAIR |
| E074 | Lean theorem is incomplete | Do not label formally verified | FURTHER_TESTING |
| E075 | Lean proof succeeds but implementation correspondence is missing | Do not claim implementation is proved correct | FURTHER_TESTING |
| E076 | Shared fixture differs across languages | Identify serialization or semantic mismatch | REPAIR |
| E077 | Dependency version differs | Record and assess reproducibility | REVIEW |
| E078 | Cross-language bridge fails | Stop downstream acceptance | BLOCKED |
| E079 | Formal and executable semantics disagree | Quarantine affected evidence | RED_TEAM |
| E080 | Independent implementation reproduces result | Record implementation and environment identity | REPRODUCED |

### F. Evidence and reproducibility

| ID | Eventuality | Required response | Disposition |
|---|---|---|---|
| E081 | All artifacts present | Verify each digest | CONTINUE |
| E082 | Artifact missing | Mark evidence incomplete | INCOMPLETE |
| E083 | Artifact digest mismatch | Reject artifact binding | REJECT |
| E084 | Artifact URI inaccessible | Preserve reference and retrieval failure | INCOMPLETE |
| E085 | Artifact origin untrusted | Separate byte integrity from authenticity | REVIEW |
| E086 | Timestamp inconsistent | Flag chronology | REVIEW |
| E087 | Machine metadata missing | Mark environment incompletely specified | REVIEW |
| E088 | Dependency lock missing | Record reproducibility limitation | REVIEW |
| E089 | Random seed missing | Record nondeterminism limitation | REVIEW |
| E090 | Primary and replay outputs match | Record reproduction evidence | REPRODUCED |
| E091 | Primary and replay outputs differ | Preserve both and investigate | DISCREPANCY |
| E092 | Same operator performs both runs | Do not claim fully independent reproduction | LIMITED |
| E093 | Same implementation performs both runs | Do not claim independent implementation | LIMITED |
| E094 | Same environment performs both runs | Record environment dependence | LIMITED |
| E095 | Replay cannot complete | Preserve failure | FURTHER_TESTING |
| E096 | Evidence is superseded | Preserve history and mark supersession | SUPERSEDED |

### G. CI and repository governance

| ID | Eventuality | Required response | Disposition |
|---|---|---|---|
| E097 | Workflow passes | Bind result to exact commit | PASS |
| E098 | Workflow fails | Retrieve logs and diagnose | REPAIR |
| E099 | Workflow queued | Do not claim success | PENDING |
| E100 | Workflow cancelled | Preserve cancellation reason | CANCELLED |
| E101 | Workflow times out | Record infrastructure or test timeout | TIMEOUT |
| E102 | Workflow skipped | Verify whether skip was permitted | REVIEW |
| E103 | Required check missing | Block acceptance | BLOCKED |
| E104 | Workflow runs on stale commit | Invalidate as final-head evidence | STALE |
| E105 | Commit changes after successful CI | Require new CI | REVERIFY |
| E106 | Concurrent commits conflict | Reconcile before merging | BLOCKED |
| E107 | Branch protection rejects merge | Preserve rejection and requirements | BLOCKED |
| E108 | PR merge attempted before gates pass | Prevent acceptance | BLOCKED |
| E109 | CI infrastructure unavailable | Preserve outage and rerun | PENDING |
| E110 | Workflow configuration altered | Review trust boundary and permissions | REVIEW |

### H. Adversarial testing and security

| ID | Eventuality | Required response | Disposition |
|---|---|---|---|
| E111 | Maliciously malformed CNF | Reject safely | REJECT |
| E112 | Extremely large CNF | Enforce resource limits | RESOURCE_LIMIT |
| E113 | Integer overflow in counts | Use checked arithmetic and reject overflow | REJECT |
| E114 | Memory exhaustion | Terminate safely and record | RESOURCE_LIMIT |
| E115 | Parser denial-of-service input | Enforce bounded parsing | REJECT |
| E116 | Path traversal in artifact URI | Reject unsafe path | REJECT |
| E117 | Artifact substitution | Verify digest and provenance | REJECT |
| E118 | Symlink or file replacement race | Use safe file handling and immutable snapshots | REVIEW |
| E119 | Dependency compromise | Verify provenance and pinned versions | QUARANTINE |
| E120 | Workflow permission escalation | Enforce least privilege | BLOCKED |
| E121 | Secrets exposed in logs | Redact contain and report | SECURITY_INCIDENT |
| E122 | Untrusted contribution modifies verifier | Require independent review and protected checks | BLOCKED |
| E123 | Fuzzing finds a crash | Preserve reproducer and regression fixture | REPAIR |
| E124 | Fuzzing finds semantic disagreement | Minimize and classify counterexample | RED_TEAM |
| E125 | Adversarial test passes unexpectedly | Investigate test adequacy | REVIEW |

### I. Research claims and mathematical governance

| ID | Eventuality | Required response | Disposition |
|---|---|---|---|
| E126 | Finite SAT instance verified | Limit conclusion to that instance | SUPPORTED |
| E127 | Finite UNSAT instance verified | Limit conclusion to that instance | SUPPORTED |
| E128 | Solver status without certificate | Do not treat as verified UNSAT | UNVERIFIED |
| E129 | Benchmark performance improves | Record bounded empirical result | SUPPORTED |
| E130 | Benchmark performance worsens | Preserve negative result | SUPPORTED |
| E131 | Claimed asymptotic improvement lacks proof | Reject generalization | UNPROVEN |
| E132 | Claimed lower bound lacks proof | Reject generalization | UNPROVEN |
| E133 | Counterexample disproves a conjecture | Preserve counterexample and revise conjecture | REJECTED |
| E134 | Independent result contradicts hypothesis | Preserve contradiction | DISPUTED |
| E135 | Proof relies on an unstated assumption | Expose and formalize assumption | REVIEW |
| E136 | Proof has a logical gap | Identify exact inference and block acceptance | REJECT |
| E137 | New evidence changes a claim | Reopen claim evaluation | REASSESS |
| E138 | Claim is independently reproduced | Record scope and assumptions | REPRODUCED |
| E139 | Claim cannot be reproduced | Preserve failure and uncertainty | DISPUTED |
| E140 | Evidence is insufficient | Do not force a binary conclusion | INCONCLUSIVE |
| E141 | P equals NP claim proposed | Require complete independently scrutinized proof | UNDER_REVIEW |
| E142 | P differs from NP claim proposed | Require complete independently scrutinized proof | UNDER_REVIEW |
| E143 | Formal theorem proves only a restricted case | Keep claim scope restricted | SUPPORTED_BOUNDED |
| E144 | Research conclusion exceeds evidence scope | Block promotion | REJECT |

### J. Operations concurrency and lifecycle

| ID | Eventuality | Required response | Disposition |
|---|---|---|---|
| E145 | Duplicate experiment submitted | Detect idempotency key | DEDUPLICATE |
| E146 | Same experiment ID has different inputs | Reject identity collision | REJECT |
| E147 | Concurrent updates to one record | Use version checks and conflict handling | CONFLICT |
| E148 | Partial database write | Roll back or recover transaction | RECOVERY |
| E149 | System restarts during execution | Recover durable state and partial artifacts | RECOVERY |
| E150 | Storage unavailable | Preserve execution state and retry safely | PENDING |
| E151 | Storage quota exceeded | Stop safely and report incomplete capture | RESOURCE_LIMIT |
| E152 | Evidence record corrupted | Restore from verified copy or quarantine | RECOVERY |
| E153 | Experiment cancelled | Retain partial evidence and reason | CANCELLED |
| E154 | Experiment superseded | Preserve lineage | SUPERSEDED |
| E155 | Research branch abandoned | Preserve findings and unresolved gaps | ARCHIVED |
| E156 | New verifier version released | Reverify affected historical artifacts | REVALIDATION |
| E157 | Schema version changes | Migrate with compatibility checks | MIGRATION |
| E158 | Historical evidence becomes invalid | Mark affected claims for reassessment | REASSESS |
| E159 | Retention policy reached | Apply authorized archival or deletion policy | GOVERNED |
| E160 | Recovery fails | Preserve incident record and block dependent claims | BLOCKED |

## Mandatory event record

Each event record includes event ID/type, experiment and claim identifiers where applicable, occurrence time, source component, exact input digest where applicable, previous and proposed states, evidence references, verification status, severity, recovery action, governance decision, commit SHA and curriculum reference. Records are append-only or versioned; corrections append superseding events rather than erasing history.

## Universal invariants

- I1: No silent failure.
- I2: No unverified evidence promotion.
- I3: No claim without traceable evidence and explicit scope.
- I4: No state transition without authorized preconditions and governance.
- I5: No discarded negative, failed, incomplete or contradictory result.
- I6: No stale CI or verification presented as current.
- I7: No recovery that destroys audit history.
- I8: No mathematical conclusion beyond evidence scope.

This is a proposed catalog of 160 identified eventualities, not proof that every possible event has been enumerated. TGA-Ω reassessment, red-team testing, production incidents and new research findings must extend it. Documentation presence is not executable coverage.


## Companion specifications

- [Machine-readable event catalog](EVENTUALITY_CATALOG.json)
- [Catalog JSON Schema](EVENTUALITY_CATALOG.schema.json)
- [Event record JSON Schema](EVENT_SCHEMA.json)
- [State transition model](STATE_TRANSITION_MODEL.md)
- [Coverage requirements](EVENT_COVERAGE_REQUIREMENTS.md)
- [Failure injection plan](FAILURE_INJECTION_PLAN.md)
- [Recovery and replay plan](RECOVERY_AND_REPLAY_PLAN.md)
- [Acceptance tests](EVENTUALITY_ACCEPTANCE_TESTS.md)

The catalog-validation workflow checks the 160 unique IDs, required operational fields, and matrix linkage. That workflow validates catalog integrity only; it does not prove runtime event coverage or verifier correctness.


## Universal registry implementation

The canonical catalog is now linked to the initial machine-readable universal registry at `UNIVERSAL_EVENTUALITY_REGISTRY.json`, constrained by `UNIVERSAL_EVENTUALITY_REGISTRY.schema.json`. See `UNIVERSAL_EVENTUALITY_IMPLEMENTATION.md` and the operating agent at `.github/agents/IMIA_OMEGA_UNIVERSAL_EVENTUALITY_AGENT.md`.

The Rust assurance crate exposes typed registry contracts and fail-closed dispatch preflight in `assurance/src/registry.rs`. CI validates catalog-to-registry identity and runs Rust formatting, compilation, tests, and Clippy.

**Coverage status remains unestablished:** all 160 rows are initially unmapped, TGA assessments are NOT_ASSESSED, and all six coverage dimensions are NOT_IMPLEMENTED. The registry does not claim event-specific handlers. A catalog consistency pass is not runtime coverage. Update an event to PASS only with an implementation reference, test reference, and exact tested commit SHA.


## E001–E020 input-integrity slice

The Rust CNF input-integrity classifier is documented in [E001–E020 implementation](E001_E020_INPUT_INTEGRITY_IMPLEMENTATION.md) and implemented in `rust/imia-cnf/src/eventuality.rs`. The `imia-cnf-assess` binary emits versioned, digest-bound candidate reports. The thin `imia.eventuality_ingest` adapter appends each complete assessment envelope to the existing `ResearchEventStore`; see [E001–E020 ResearchEventStore ingest](E001_E020_RESEARCH_EVENT_INGEST.md). CampaignEvidenceRegistry resolution and TECT-X authorization remain pending, so no event mapping or six-dimension coverage status is promoted.


### E001-E020 claim-linked evidence review handoff

The first governed handoff is implemented by imia.eventuality_ingest.request_evidence_review: it binds an assessed candidate occurrence to a persisted assessment, a registered proof claim, and already-registered evidence IDs explicitly linked to that claim. It appends a human-review request to the existing ResearchEventStore; it does not create EvidenceRecords, campaign execution records, or claim transitions. See E001_E020_RESEARCH_EVENT_INGEST.md. Coverage remains unpromoted pending exact-head CI, human review, and independent verification.


## Module 13 — TECT durable lifecycle slice (local IDs; not canonical E001–E160)

| Slice ID | Trigger / precondition | Required response and transition | Evidence required | Failure response / recovery | Terminal disposition | Test / governance |
|---|---|---|---|---|---|---|
| M13-11 | TECT transition requested without ApprovalRegistry or approval ID | Reject before state mutation; no TECT transition | Request envelope, actor/requester, exact commit | Append TECT_X_TRANSITION_REJECTED; request new authorized approval | BLOCKED / DEFER | `test_transition_without_approval_fails_closed`; host identity callback required |
| M13-12 | Approval is expired, revoked, consumed, mismatched, or signed for another request | Reject one-time approval consumption | Approval ID, request digest, signature, audit chain | Preserve rejection event; issue a new approval only after review | BLOCKED / DEFER | ApprovalRegistry lifecycle tests plus Module 13 replay tests |
| M13-13 | REPRODUCED requested without a matching independently validated campaign | Reject transition | CampaignExecutionRecord, reproduction payload/digest, evidence links, distinct implementation/operator/environment | Keep claim at prior state; obtain valid independent reproduction or remain INCONCLUSIVE | BLOCKED / INCONCLUSIVE | `test_reproduced_requires_campaign_registry_independent_record`; CampaignEvidenceRegistry authoritative |
| M13-14 | Transition preflight fails (bad evidence, wrong review request, illegal state, missing approval) | Append a rejection event; do not apply requested transition | Attempt digest, failure type/reason, requester, session, current event-chain head | Replay ignores rejection for claim state but preserves it for investigation | BLOCKED / DEFER | Negative tests assert TECT_X_TRANSITION_REJECTED is durable |
| M13-15 | Authorized transition lacks exact source commit SHA | Reject before approval consumption | Exact 40-character lowercase Git SHA | Retain rejection event; caller must bind a new request to the intended commit | BLOCKED | Commit-binding validation; no null-SHA authorized transition |
| M13-16 | CampaignEvidenceRegistry changes after review or transition | Reject transition/replay when registry, claim, or evidence digest differs | Registry snapshot digest, claim statement digest, evidence record digests | Preserve original event; re-review and append a new decision; do not rewrite history | QUARANTINED / REASSESS | Registry-drift replay test |
| M13-17 | Approval is consumed but ResearchEventStore append fails | Do not retry with consumed approval | Approval recovery snapshot and failed append diagnostics | Reconcile consumed approval against session history; issue new approval only after explicit review | RECOVERY_REQUIRED | Crash-window fault injection pending |
| M13-18 | TECT event type has no canonical E001–E160 mapping | Emit explicit UNCLASSIFIED record and investigation flag | Event type, source, exact commit where available, curriculum reference | Review taxonomy; do not infer a canonical event ID | UNCLASSIFIED / INVESTIGATION_REQUIRED | Catalog remains 160 canonical events; taxonomy review pending |

All M13 rows are scope-specific integration obligations, not additions to the canonical E001–E160 catalog and not PASS coverage. Current status remains NOT_TESTED until exact-head workflow evidence is attached.

| M13-19 | Process restarts after authorization intent is appended but before approval consumption | Replay identifies the pending intent; resume only if the same approval remains ISSUED and its exact request/snapshot still match | Intent event, approval ID, request digest, historical approval snapshot | Mismatch or terminal approval blocks; do not issue implicit retry | PENDING / RESUMABLE | Resume-path fault injection pending; ApprovalRegistry host trust root required |
| M13-20 | Approval is consumed but final TECT transition append is missing | Preserve intent and rejection; block projection replay pending manual reconciliation | Consumed approval record, signed historical registry snapshot, failed append diagnostics | Never reuse approval; reconcile against ResearchEventStore and ApprovalRegistry history | RECOVERY_REQUIRED | Post-consumption append-failure test authored; exact-head execution pending |

### Executable local event taxonomy

The Module 13 executable catalog is `MODULE_13_EVENT_CATALOG.json`, validated by `MODULE_13_EVENT_CATALOG.schema.json` and `scripts/validate_module13_event_catalog.py`. It defines M13-TECT-001..006 and must match the runtime `EVENT_SCOPE_IDS` mapping. These local scope IDs do not replace the canonical event identifier: emitted records retain `event_id=UNCLASSIFIED`, `classification_status=UNCLASSIFIED`, and `investigation_required=true` until a governed mapping to E001–E160 is approved. The event schema permits optional local-scope classification metadata while preserving the canonical ID constraint.

| M13-21 | Review request points to missing, duplicate, non-candidate, or promoted assessment | Require exactly one prior CNF_INPUT_ASSESSMENT_RECORDED event with candidate_only=true and evidence_promotion=NOT_AUTHORIZED | Persist assessment ID as experiment_id and exact input SHA-256 as input_digest; replay rechecks both | Reject and append a transition-rejection event; no evidence promotion | BLOCKED / DEFER | Assessment-binding code and schema test authored; exact-head CI pending |

| M13-22 | ApprovalRegistry audit chain is corrupted before intent creation | Verify `audit_is_valid` before writing authorization intent or consuming approval | Signed approval snapshot, audit chain digest, rejection record | Reject and append transition-rejection event; no intent/transition | BLOCKED / QUARANTINED | `test_tampered_approval_audit_chain_blocks_before_intent`; exact-head CI pending |

| M13-23 | Independent campaign reproduces a different input than the reviewed candidate | Require campaign configuration input_digest to equal the exact assessment input digest | Persist assessment event digest, input digest, candidate occurrence IDs, and campaign run reference | Reject reproduction and retain the negative attempt; do not promote state | BLOCKED / DEFER | `test_reproduced_transition_rejects_campaign_for_different_input_digest`; exact-head CI pending |

The M13-23 reproduction gate also requires `ReproductionArtifact.input_digest` to equal both `CampaignExecutionRecord.configuration.input_digest` and the reviewed assessment input digest; registry validation and TECT replay check the same equality.


## R25-18 scoped eventuality assessment — PR #1103

This subsection specializes the canonical Lean-build, incomplete-proof, stale-evidence and recovery eventualities to the DRAT signed-literal projection proof. It does not add new canonical E-codes or claim universal coverage.

| Local occurrence | Trigger / precondition | Required behavior and transition | Evidence and failure response | Recovery / terminal disposition | Test / governance |
|---|---|---|---|---|---|
| R25-18-01 | A successful wire literal decode is projected to a Lean variable index; decoder returns `some decoded`. | Require `decoded.varId = wireLiteral.natAbs - 1`; theorem may be used only under the successful-decode hypothesis. | Preserve Lean source, exact input, compiler output and commit. If proof fails, classify as formal-build failure; do not promote theorem. | Repair proof without weakening decoder contract; otherwise BLOCKED / UNVERIFIED. | `decodeWireLiteral_varId` plus positive and negative boundary fixtures; Lean kernel compilation and axiom audit required. |
| R25-18-02 | A successful wire literal decode is projected to polarity. | Require `decoded.positive = decide (0 < wireLiteral)`. | Preserve diagnostic and exact source revision; a failed fixture is not a theorem failure unless the theorem module itself fails. | Correct fixture/proof script; retain failed run; terminal status remains UNVERIFIED until build passes. | `decodeWireLiteral_positive` plus positive/negative fixtures; Lean kernel compilation and axiom audit required. |
| R25-18-03 | A projection fixture leaves a goal unsolved. | Fail closed; downstream axiom audit and adversarial fixture steps remain SKIPPED/BLOCKED, never PASS. | Retain raw Lean diagnostic and exact head SHA. | Apply the smallest proof-script correction; create a new commit and rerun exact-head workflows. | Regression requires exact-hypothesis closure and complete target build. |
| R25-18-04 | Aggregate `lake build IMIA` fails on the same fixture target. | Treat as a dependent manifestation of the same compile defect unless independent evidence shows another cause. | Preserve aggregate log and target name; do not misclassify it as unrelated package failure. | Repair source fixture, then rerun aggregate build at new head. | Aggregate build and per-module build both required. |
| R25-18-05 | Workflow endpoint reports failure but job diagnostics are unavailable. | Classify as CI-OBSERVABILITY / BLOCKED; do not infer the failing step. | Preserve run ID, URL, conclusion, and failed job/log retrieval attempt. | Retry retrieval or rerun workflow through an authorized trigger; no status promotion until actionable result exists. | Workflow-run metadata and log/artifact availability check. |
| R25-18-06 | A later commit changes proof or fixtures after prior successful CI. | Mark earlier results STALE for acceptance of the new head. | Bind each result to its exact SHA; retain prior run as history. | Re-run required checks at the new head. | Exact-head workflow check; no stale-result reuse. |
| R25-18-07 | Rust wire parser / JSON / serde semantics are assumed to match this Lean decoder. | Do not infer cross-language refinement from typed-value projection lemmas. | Record the missing refinement boundary explicitly. | Separate future refinement work item with Rust source and shared byte-level fixtures. | NOT_IMPLEMENTED in this PR; governance blocks end-to-end bridge claim. |

### PR #1103 observed occurrence record

At head `3b62c1f37068dc053a36d45f48ce533d65186b30`, the Lean bridge module built, but fixture compilation reported unsolved goals at `DRATWireRecordBridgeFixtures.lean:141` and `:150`. The diagnostic context showed the hypotheses `hpositive` and `hvar` were already identical to their respective goals; the fixture's `norm_num` invocations failed to close those goals. The repair at `35262d6cb12d3ee679c13b791538b4c692145d97` uses `exact hpositive` and `exact hvar`.

The same fixture target caused the aggregate `lake build IMIA` failure. Rust formatting/tests/Clippy and Python adapter tests passed in that run; Lean axiom audit and adversarial fixture steps were skipped after the build failure. The repaired head has not yet produced actionable exact-head job diagnostics, so the repaired proofs remain **implemented, not yet CI-verified**. No independent reproduction or Rust-to-Lean refinement is claimed.


## R25-19 scoped eventuality assessment — successful literal domain

This assessment reuses canonical catalog events and does not create new E-codes or a competing registry.

| Local occurrence | Trigger / precondition | Required behavior | Evidence / failure response | Recovery / terminal disposition | Test / governance |
|---|---|---|---|---|---|
| R25-19-01 | A consumer receives a successfully decoded wire literal. | Establish the source integer is nonzero; zero remains a rejected terminator. | Kernel-checked implication from successful decode to nonzero; retain source and exact commit. | If proof/build fails, preserve diagnostics and keep theorem UNVERIFIED. | `decodeWireLiteral_success_nonzero`; exact-head Lean build and axiom audit required. |
| R25-19-02 | Positive signed-literal fixture is decoded. | Preserve nonzero precondition for positive input. | Fixture must compile; failed proof remains a negative result. | Correct proof without changing decoder semantics. | Positive fixture plus general theorem application. |
| R25-19-03 | Negative signed-literal fixture is decoded. | Preserve nonzero precondition for negative input. | Fixture must compile; failed proof remains a negative result. | Correct proof without changing decoder semantics. | Negative fixture plus general theorem application. |
| R25-19-04 | A downstream proof omits the successful-decode precondition. | Do not infer nonzero for arbitrary raw wire integers. | Theorem hypothesis must remain explicit; raw zero is outside successful decode. | Keep downstream claim blocked until it supplies the decode hypothesis. | Universal fixture documents implication boundary; no unconditional claim is authorized. |
| R25-19-05 | A later source change alters zero handling. | Mark earlier theorem evidence stale and rerun all dependent checks. | Bind verification to exact commit and preserve previous results. | Rebuild, re-audit, and independently reproduce. | Exact-head workflow and clean-checkout reproduction. |

Documentation records intended handling only; executable coverage is not promoted until the exact-head checks pass.


### PR #1103 post-repair evidence correction

The earlier pending-verification sentence above is historical and superseded for repaired head `634ddb6404bff0219174695848947b9812076338`: IMIA three-language assurance run `52614426901` passed all four jobs, including Lean build, axiom audits, adversarial fixtures, Rust formatting/tests/Clippy, and Python Ruff/pytest. Eventuality catalog validation `52614426908`, universal registry `52614426913`, and canonical polynomial coefficients `52614426839` passed. General push CI and curriculum-evidence runs failed without retrievable job records and remain BLOCKED / unclassified. Independent clean-checkout reproduction and Rust-to-Lean refinement are not claimed.


## R25-20 scoped eventuality assessment — DIMACS variable-count bound

| Local occurrence | Trigger / precondition | Required behavior | Executable evidence | Failure/recovery/governance |
|---|---|---|---|---|
| R25-20-01 | Absolute literal variable equals header variable count | Accept both signs; map to zero-based index vars - 1. | Lean positive/negative boundary fixtures; Rust parser test. | If either rejects, retain both results and classify boundary disagreement. |
| R25-20-02 | Absolute literal variable exceeds header count by one | Reject; never return a truncated or partial clause. | Lean positive/negative out-of-range fixtures; Rust whole-sequence rejection test. | Preserve error; block typed bridge promotion pending correction. |
| R25-20-03 | Header declares zero variables but proof supplies nonzero literal | Reject all nonzero literals. | Lean zero-domain fixture; Rust zero-variable tests. | No fallback to unbounded decoder in the bounded path. |
| R25-20-04 | Out-of-range record occurs after a valid record | Reject the complete decoded record sequence. | Rust regression test; Lean clause-level mapM rejection fixture. | Preserve valid prefix only as diagnostic context, never as accepted full decode. |
| R25-20-05 | Future code uses the legacy unbounded decodeWireLiteral where a DIMACS bound is required | Require the bounded decoder at the integration boundary. | Static review plus future bounded record-decoder integration test. | Legacy function remains for signed-i64-only facts; governed scope must not call it as full DIMACS validation. |

This is a scoped inventory, not a claim of exhaustive event coverage. Documentation entries do not count as executable coverage.


### R25-20 format failure event update

R25-20 first-head Rust CNF companion run 52617676536 failed at cargo fmt because of one extra blank line before the added test. Exact job log identified the whitespace-only diff. Corrected in commit cd7a52ea50d61e9b29c513ff8813da250462d28a. Mark earlier-head results stale; rerun Rust CNF, DRAT assurance, Lean and aggregate checks at the corrected head.


### R25-20 Lean proof failure and recovery event

| Local occurrence | Trigger / precondition | Classification | Required handling | Evidence at source head | Recovery / governance |
|---|---|---|---|---|---|
| R25-20-06 | Lean proof script calls `split` after simplification has eliminated the conditional | PROOF_SCRIPT_FAILURE | Preserve failing log; do not mark theorem verified; do not skip downstream audits as PASS | Three-language run `52618977951` and polynomial run `52618978243`, both at `9bf350478722a1a7ee919fedfecae6c0ec0b6c55`, identify `DRATWireRecordBridge.lean:346` | Replace brittle tactic with explicit bound case analysis; rerun exact-head Lean build and dependent audits |
| R25-20-07 | Aggregate Lean build fails before axiom audit/adversarial fixtures | BLOCKED_DEPENDENT_CHECKS | Mark those steps SKIPPED/BLOCKED, never PASS | Lean job shows axiom audit and adversarial fixtures skipped after build failure | Rerun both only after the corrected Lean target builds |
| R25-20-08 | General push workflows conclude failure but expose no job records | UNCLASSIFIED_WORKFLOW_FAILURE | Preserve run IDs and classify cause as unknown; do not infer a failing step | Push runs `52618969727` and `52618971644` returned empty job arrays | Investigate workflow-level event/configuration/permissions; keep BLOCKED until job-level evidence exists |

The proof correction is committed at `e1e0b56d43cc6151f363e5d330ffd110f6217448`; continuity documentation records the observed failure and repair. These events remain NOT_TESTED at the corrected head until fresh workflow evidence arrives. The passing Rust, schema, registry, and DRAT reproduction runs at the prior head are stale for acceptance of the correction.



### R25-20 exact merge-head event dispositions

The bounded decoder's implementation and formal proof were exercised at exact source head `350caf7fb9e0c0082c1ca1d68d3620deacac493f`, merged by commit `cb13cfc8073e5d47bcf7d22195ef122231d080e6`.

| Event | Merge-head evidence | Disposition |
|---|---|---|
| Inclusive positive/negative DIMACS upper bound | Rust CNF and DRAT assurance passed; Lean formal library and fixtures compiled in three-language assurance | PASS for scoped implementation/build/test |
| First out-of-range positive/negative literal | Rust CNF/DRAT assurance and Lean fixture build passed | PASS for scoped implementation/build/test |
| Nonzero literal under zero-variable bound | Rust CNF and Lean fixture build passed | PASS for scoped implementation/build/test |
| Later invalid record rejects whole Rust sequence | Rust CNF/DRAT assurance passed | PASS for Rust regression |
| Bounded decode range theorem | Lean formal library build and DRAT sequence axiom audit passed | VERIFIED at exact tested head |
| Lean proof-script failure | Corrected explicit `by_cases` proof compiled in aggregate Lean build | RECOVERED; original failure retained historically |
| Axiom audit and adversarial formal checks blocked by earlier build | Exact-head three-language workflow completed both relevant audits and adversarial fixtures | PASS at merge head |
| E19 clean-hosted-runner reproduction | E17/E18 corpus reproduced at exact target commit | PASS for those corpora; NOT evidence of independent reproduction of this new bound contract |
| Generic push CI and curriculum intake no-job failures | Runs `52621085214` and `52621086869`; jobs API returned zero jobs | BLOCKED / UNKNOWN; no logs or step evidence |

No aggregate eventuality coverage percentage is inferred: the inventory is scoped, and passing selected tests does not establish that every documented event has executable detection, handling, persistence, recovery, and governance coverage.


## R25-21 — record-level variable-bound eventualities

| Eventuality | Required behavior | Implementation / evidence | Status |
|---|---|---|---|
| Valid Add at inclusive variable bound | Accept positive and negative literal at variableCount | Rust regression plus Lean bounded-record fixture | IMPLEMENTED; verification pending |
| Valid Delete at inclusive variable bound | Apply same bound as Add | Rust regression plus Lean shared decoder | IMPLEMENTED; verification pending |
| In-range literal followed by out-of-range literal in one record | Reject whole record; return no partial clause | Lean record fixture; Rust parser error | IMPLEMENTED; verification pending |
| Later record contains out-of-range literal | Reject whole collection; return no decoded prefix | Lean collection fixture; Rust regression | IMPLEMENTED; verification pending |
| Zero-variable empty clause | Preserve valid empty clause for Add/Delete | Lean and Rust fixtures | IMPLEMENTED; verification pending |
| Zero-variable nonempty clause | Reject every nonzero literal | Lean and Rust fixtures | IMPLEMENTED; verification pending |
| Source-line provenance | Preserve physical line numbers across comments/blank lines | Rust regression; Lean record constructor retains line | IMPLEMENTED; verification pending |
| Legacy unbounded decoder selected by downstream caller | Do not imply it enforces DIMACS bound; audit call sites and migrate security-sensitive paths | Explicit bounded APIs added; consumer audit not yet complete | OPEN |
| Rust/Lean record projection mismatch | Fail exact-head tests; retain ordered bounded clause projection theorem | Lean theorem and fixtures; exact-head build not yet observed | PENDING |
| JSON bytes / Serde decoding mismatch | Must be separately tested and formally scoped | Not implemented by this increment | NOT IMPLEMENTED |

No aggregate coverage percentage is inferred. These rows describe scoped obligations, not full DRAT verification or proof-system soundness.


### R25-21 observed failure — Rust formatting

- Workflow `52624682065`, job `162847676664`, exact PR source head `f54698ef8c1f5e492008fe201fc28affc6a3c0d1): `cargo fmt --check` failed on whitespace/line wrapping in the newly added test file. Tests and Clippy were skipped, not passed or failed.
- Repair: commit `d2b424adf0b08b284cc0c936dec3c16afe42ef84` applies the formatter's exact line layout.
- Corrected-head reruns are pending. Do not promote the R25-21 contract to verified based on this repair commit alone.


### R25-21 Rust verification update

- Corrected PR head `ab707253624616f41c425a94588cfc0a37af64ff`: Rust CNF workflow `52624844372` PASS (format, all-target tests, Clippy).
- This supersedes the initial formatting-only failure for the Rust CNF gate. Lean aggregate build, axiom audits, and independent reproduction remain pending.



## R25-22 — unbounded-adapter removal and consumer-audit eventualities

| Eventuality | Required behavior | Implementation / evidence | Status |
|---|---|---|---|
| Internal caller selects legacy unbounded record decoder | No unbounded default API remains in the Lean bridge | Removed unbounded `decodeWireRecord` / `decodeWireRecords`; migrated bridge fixtures to `decodeWireRecordsWithin 3` | IMPLEMENTED; Lean verification pending |
| Future record consumer omits DIMACS variable count | Call must fail to compile until caller supplies the formula bound | Bounded-only record/collection signatures | IMPLEMENTED; compile verification pending |
| Record source-line provenance changes during bounded conversion | Preserve exact physical source line | Added `decodeWireRecordWithin_sourceLine` and collection ordered source-line theorem | IMPLEMENTED; Lean verification pending |
| Add/Delete identity changes during bounded conversion | Preserve operation tag and order | Added bounded record kind theorem and collection ordered-kind theorem | IMPLEMENTED; Lean verification pending |
| Record cardinality changes | One accepted input record maps to exactly one output record | Added bounded collection length theorem | IMPLEMENTED; Lean verification pending |
| Out-of-repository caller still uses old unbounded names | Breaking API migration must be surfaced, not silently inferred | Old names removed; no external consumers are observable from repository search | EXTERNAL DEPENDENCIES UNKNOWN |
| JSON bytes / Serde values differ from Lean wire structures | Parse and validate the exact serialized bytes, then establish field correspondence | Not implemented in R25-22 | NOT IMPLEMENTED |

R25-22 intentionally narrows the claim: it removes the unsafe in-repository API path and proves bounded field projections. It does not yet parse JSON in Lean or establish Rust Serde-to-Lean byte refinement.



### R25-22 workflow and reproduction dispositions

| Event | Evidence | Status |
|---|---|---|
| Bounded-only API migration Lean build | Three-language workflow `52625810020` queued at last inspection | PENDING |
| Rust regression and lint | Rust CNF workflow `52625810286` queued | PENDING |
| Lean replay and DRAT C++ differential/sanitizers | Workflows `52625810440` and `52625810142` queued | PENDING |
| Registry, axiom fixture, catalog, and Lean-to-Rust bridge | Workflows `52625810122`, `52625810035`, `52625810005`, `52625810162` queued | PENDING |
| Independent R25-21/22 reproduction | E19 `52625809952` reproduced E17/E18 only | NOT PERFORMED for new contract |
| Generic push CI / curriculum intake | Runs `52625802284` and `52625803723`, zero jobs exposed | UNKNOWN / UNCLASSIFIED |

Queued is not PASS. E19's prior corpus reproduction is not evidence for the new bounded-only Lean API migration.

### R25-22 observed Lean fixture failure and repair

| Occurrence | Observed failure | Root cause | Repair | Verification / disposition |
|---|---|---|---|---|
| R25-22-01 | DRATWireRecordBridgeFixtures.lean referenced missing polarity, variable-index, and nonzero projection theorems | Fixture/API drift: the bounded-only migration removed the theorem declarations while leaving their consumers | Restore decodeWireLiteral_positive, decodeWireLiteral_varId, and decodeWireLiteral_success_nonzero, each conditional on successful decoding | Corrected-head Lean build pending; no theorem promotion yet |
| R25-22-02 | Cardinality fixture left an unsolved goal | simp did not reduce the concrete Option.map List.length expression through the bounded decoder | Use decide for the closed finite equality | Corrected-head Lean build pending; no theorem promotion yet |

These are software/proof-script repair records, not new canonical E-codes. They do not count as additional event coverage or as proof of JSON-byte/Serde refinement.

- **R25-22 proof hardening:** commit 3961b54bcb3e1a81fb60879a67dc45e476ba5b15 makes the nonzero theorem's contradiction proof explicit. This is a proof-script change; corrected-head Lean verification remains pending.
- **E19 reproduction boundary:** run 52628143787 PASS covers the established E17/E18 DRAT reference/profile corpus and E22/E23/E24 fuzz, metamorphic, and adversarial tests against reference commit 2e3b2dc0ecf938addbd779d42877b6ed69d9a985. It does not reproduce the R25-22 Lean API migration or new projection lemmas.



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


## Rust EventJournal scoped GTP append adapter

Commit `1a595eba820a7a7c8bc109a7807614571e049ba4` adds
`EventJournal::append_gtp_scoped`. It accepts only GTP-01-001 through
GTP-01-023, stores the local scope identifier in the event type, and forces the
canonical event ID to remain `UNCLASSIFIED`. The existing EventRecord validation
continues to prohibit unclassified-event evidence promotion. Rust regression
tests cover a valid local append and rejection of an out-of-range local ID.

This is a Rust-side scoped append adapter into the existing journal, not yet a
Python-to-Rust bridge or a complete per-event lifecycle integration. The tests
must pass on the exact PR head before this control is counted as verified.

### R25-23 — JSON-byte decoder obligations (implementation; verification pending)

| Occurrence | Boundary / failure class | Implemented control | Required evidence | Current status |
|---|---|---|---|---|
| R25-23-01 | JSON syntax and top-level shape | Lean `Json.parse`; require an array | Actual shared fixture bytes plus malformed/top-level-negative corpus | Implemented; run pending |
| R25-23-02 | Record field ambiguity | Exactly three fields; missing, extra, and duplicate keys rejected | 23 negative JSON cases | Implemented; run pending |
| R25-23-03 | Operation-tag drift | Only exact Rust Serde spellings Add/Delete accepted | Positive mixed Add/Delete fixture and unknown-tag rejection | Implemented; run pending |
| R25-23-04 | Numeric coercion / precision loss | Integer-only JSON decoding; signed-i64 and source-line bounds | Fractional, exponent, i64-min, overflow, negative/zero/oversized cases | Implemented; run pending |
| R25-23-05 | Formula-domain bypass | Parsed records pass through `decodeWireRecordsWithin` with explicit DIMACS bound | Out-of-range positive/negative and exact fixture comparison | Implemented; run pending |
| R25-23-06 | Order/provenance loss | Runtime checks pin six ordered records, clauses, kinds, and source lines | Exact shared fixture consumed by Lean; Rust serializer byte comparison | Implemented; run pending |

These are implementation-specific failure classes, not new canonical E-codes and not claims of 960 verified controls. No all-input Rust-to-Lean refinement or independent reproduction is claimed.

### R25-23 observed executable-entry failure and correction

- **Observed run:** three-language assurance run `52631760876`, Lean job `162871628870`, step `Execute Rust shared DRAT JSON fixture in Lean`, failed with `(interpreter) unknown declaration 'main'`. The aggregate `lake build IMIA` step had already passed; subsequent axiom and adversarial steps were skipped because the script invocation failed.
- **Root cause:** the executable declaration was nested inside namespace `IMIA.Complexity.DRAT`, while `lean --run` resolves a root-level `main` entry point.
- **Correction:** commit `817eb6a7f9bb0726270fb4d63009b9f01e6c7364` closes the namespace before declaring global `main` and uses fully qualified decoder/test references. No parser acceptance rule or formal decoder semantics changed.
- **Disposition:** harness integration defect corrected in source; exact-head rerun is still required. The old run remains FAILED and is not overwritten or promoted. Independent reproduction remains NOT PERFORMED.

## ResearchOS vertical workflow local eventuality overlay (PR #1227)

The host-governed action execution/restart subsystem has a local RVO-001–RVO-009 overlay at `RESEARCHOS_VERTICAL_WORKFLOW_EVENTUALITY.json`, with a strict adjacent schema. It covers repeated adapter failures, process interruption after intent, malformed adapter results, malformed/duplicate attempt ledgers, mismatched outcome identity, corrupt event-store history, idempotency-key drift, unavailable adapter idempotency, and unclassified runtime events. These IDs remain component-local and canonical UNCLASSIFIED pending taxonomy review; they do not increase E001–E160 coverage.

Runtime implementation in this increment: distinct append-only intent/outcome identities per attempt; monotonic attempt numbers; completion records bound to attempt number; stable idempotency key; uncertain-outcome capture for adapter and result-validation failures; semantic attempt-ledger validation; and fail-closed recovery. RVO-008 adapter capability enforcement and RVO-009 runtime unknown-event adapter remain NOT_IMPLEMENTED. All six dimensions remain NOT_TESTED for RVO-001–RVO-007 until exact-head acceptance passes; classification remains NOT_IMPLEMENTED for all local IDs. No PASS is claimed from catalog/schema validation.


Legacy retry history is separately tracked as RVO-010. The current adapter accepts only the exact pre-attempt-number event identity form as attempt 1, verifies the stable idempotency key, and appends subsequent numbered attempts without rewriting legacy records. Exact-head test evidence is pending; the legacy row remains NOT_TESTED.
