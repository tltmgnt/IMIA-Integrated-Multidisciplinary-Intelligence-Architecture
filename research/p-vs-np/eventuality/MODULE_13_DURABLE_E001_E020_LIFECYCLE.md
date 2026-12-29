# Module 13 — Durable E001–E020 Event Lifecycle

**Status: IMPLEMENTED — VERIFICATION PENDING**

## Objective

Implement a bounded, replayable lifecycle bridge for E001–E020 candidate observations using the repository's existing authorities:

- Rust CNF assessment remains the source of candidate classification.
- `ResearchEventStore` remains the authoritative append-only session event store.
- `CampaignEvidenceRegistry` remains the evidence and claim-link resolution authority.
- `tect_controller.Controller` remains the TECT-X transition model; the new adapter reconstructs its projection from durable events.

No competing event store, evidence registry, event catalog, or governance state machine is introduced.

## Implemented vertical slice

New module: `src/imia/tect_event_lifecycle.py`.

1. **Durable proposal:** `propose_durable_claim` resolves exactly one claim in the existing proof registry, preflights the TECT controller, and appends a hash-chained `TECT_X_CLAIM_PROPOSED` event.
2. **Durable transition:** `record_durable_transition` replays the current durable TECT history, validates the requested transition against the existing controller, and appends `TECT_X_TRANSITION_RECORDED`.
3. **Evidence resolution:** evidence IDs must resolve in `CampaignEvidenceRegistry`, validate as `EvidenceRecord`, and be linked to the exact claim.
4. **Review binding:** `SUPPORTED` and `REPRODUCED` transitions require a unique, prior `CNF_EVIDENCE_REVIEW_REQUESTED` event in the same session, for the same claim, whose registered evidence digests cover the transition evidence.
5. **Replay:** `replay_tect_controller` reconstructs the TECT controller from the verified `ResearchEventStore` history. Governed transitions are rechecked against their prior review request and stored evidence-digest mapping during replay.
6. **Crash recovery:** the event store is the source of truth. A controller projection can be rebuilt after process restart; no mutable controller state is treated as durable independently of the event log. Preflight uses one verified history snapshot, and the append's expected sequence/hash-chain link rejects an interleaving writer rather than persisting a transition checked against stale state.
7. **Fail-closed behavior:** duplicate proposals, invalid state transitions, unresolved/unlinked evidence, missing/mismatched review requests, malformed durable mappings, and invalid replay histories are rejected before a new event is appended (or rejected during replay).

## Authority and interpretation boundaries

- The requester label is caller-supplied audit metadata, not an authenticated identity. The approving identity is checked by the existing `ApprovalRegistry` host `authorize_approver` callback and an HMAC-signed, one-time approval. Host identity-provider correctness and signing-key custody remain trust boundaries; this adapter does not independently establish them.
- TECT lifecycle state is a replayable decision projection. It does not silently mutate `ProofRegistry` claim status.
- Event and evidence digests establish consistency/linkage, not source authenticity or resistance to an attacker able to rewrite the database and its integrity metadata.
- Candidate E001–E020 observations remain candidate-only. They are not automatically registered as evidence.
- A `SUPPORTED` or `REPRODUCED` TECT transition is an explicitly authorized lifecycle decision, not a mathematical proof or scientific-truth determination. `REPRODUCED` resolves a `CampaignExecutionRecord` from `CampaignEvidenceRegistry` and requires `validate_campaign` to pass, including output/reproduction digest agreement and distinct implementation, operator, and environment identities. The adapter validates the registered record; it does not itself rerun the independent computation.
- Atomicity is guaranteed per ResearchEventStore append. Approval intent and recovery snapshots are embedded in the event journal, but CampaignEvidenceRegistry remains caller-managed and is not transactionally committed with the event store. Review requests pin registry/evidence digests; later mismatches block transition/replay.

## Regression coverage authored

`tests/test_tect_event_lifecycle.py` covers:

- proposal and transition durability across store reopen, including signed approval recovery;
- replay equivalence and rejection of unresolved authorization intents;
- no silent ProofRegistry promotion;
- missing/mismatched review request and unresolved/empty evidence rejection;
- CampaignEvidenceRegistry drift and invalid campaign reproduction rejection;
- duplicate proposal, illegal transition, revoked/missing approval, and self-approval rejection;
- interleaving-writer and append-interruption fault injection;
- safe resumption of an ISSUED intent and no reuse of a terminal approval.

These tests are **authored, not yet reported as passed**. Exact-head pytest, Ruff, existing event-store/ingest/controller regression suites, and hosted CI remain required.

## Acceptance gates still open

| Gate | Required evidence | Current status |
|---|---|---|
| G1 | Exact-head Python focused and full regression tests | PENDING |
| G2 | Ruff/static checks | PENDING |
| G3 | Failure injection for append interruption, concurrent writers, malformed/tampered review mappings, and registry drift | PARTIAL / PENDING |
| G4 | Independent reproduction from a clean checkout at exact SHA | PENDING |
| G5 | Authenticated requester identity, role-policy administration, and externally governed key custody beyond the host ApprovalRegistry callback | NOT IMPLEMENTED |
| G6 | Durable registry snapshot/transactional cross-store consistency | NOT IMPLEMENTED |
| G7 | Formal refinement proof of Python projection and transition policy | NOT IMPLEMENTED |

## Coverage disposition

This increment closes an integration gap for durable TECT lifecycle event recording and replay. It does **not** establish that all E001–E020 classifier outputs have authoritative canonical handler mappings, all six eventuality coverage dimensions, or complete recovery and governance coverage. Do not mark E001–E020 or Module 13 complete until exact-head tests, adversarial checks, and independent reproduction pass. Do not change canonical registry rows to PASS based only on the existence of these adapter functions.


## Assurance hardening added after initial PR checks

The first exact-head CI run found that the focused pytest suite passed (49 tests at that earlier head), but Ruff failed because the new workflow linted unrelated pre-existing files with baseline lint findings. The workflow was narrowed to lint only the Module 13 adapter and its new tests; no existing source was auto-formatted or behavior-changed to conceal those findings.

The lifecycle was then hardened against three material gaps:

1. **Authenticated one-time transition approval:** the adapter now requires the existing `ApprovalRegistry`. It binds a canonical approval request to session, claim, action, requester, rationale digest, evidence IDs, reproduction record, review request, registry snapshot digest, exact assessment event digest, input SHA-256, candidate occurrence IDs, and exact commit SHA. It checks the host authorization callback through `ApprovalRegistry.issue`, rejects self-approval, consumes the one-time approval, and stores the approval ID, request envelope/digest, signature, consumed time, and audit-valid marker in the event record. Replay requires the restored ApprovalRegistry and verifies the consumed record against the durable event.
2. **Independent reproduction authority:** `REPRODUCED` now requires a matching `CampaignExecutionRecord` in the existing `CampaignEvidenceRegistry`. The registry's `validate_campaign` must pass, including output/reproduction digest and payload agreement plus distinct implementation, operator, and environment identities. A caller-supplied string alone is no longer sufficient.
3. **Registry-drift and negative-result handling:** replay requires the current CampaignEvidenceRegistry snapshot and compares its digest, claim statement, evidence records, and campaign reproduction against the decision event. Rejected transition attempts append `TECT_X_TRANSITION_REJECTED` records with DEFER/FAILED/BLOCKED disposition rather than silently disappearing. These rejection records are not applied to the TECT claim projection.

TECT event records carry the existing EVENT_SCHEMA audit fields inside the ResearchEventStore payload. Because the new TECT event types do not yet have canonical E001–E160 mappings, they are explicitly marked `event_id=UNCLASSIFIED`, `classification_status=UNCLASSIFIED`, and `investigation_required=true`; they are not counted as canonical event coverage. Durable proposals and authorized transitions require a lowercase 40-character exact `commit_sha`. Attempts without a valid commit identity are rejected and retained as negative-result events; they do not create a proposal or transition.

### Remaining integration risks

- ApprovalRegistry remains an in-memory authority, but the TECT adapter persists its signed recovery snapshots in ResearchEventStore authorization-intent, transition, failure, and rejection events. The host must securely retain the signing key and identity authorizer; key custody and atomic transactions with any external approval service remain outside this adapter.
- Approval consumption precedes the ResearchEventStore append. If the append fails after approval consumption, the approval audit records a consumed-but-uncommitted authorization. Reconciliation is required; the approval must not be reused.
- The adapter does not atomically commit the CampaignEvidenceRegistry snapshot and ResearchEventStore event in one database transaction. It pins and revalidates the registry digest; a changed snapshot blocks replay.
- The host-provided `authorize_approver` callback and signing-key custody remain trust boundaries. The adapter cannot prove the host's identity source is correct.
- Failure-injection for crash between approval consumption and event append, signing-key rotation, approval revocation/expiry races, and concurrent approval consumption remains pending.
- The new event types remain UNCLASSIFIED in the canonical E001–E160 inventory pending formal taxonomy review.

Tests are authored for approval enforcement, recovered ApprovalRegistry replay, evidence/claim/review binding, CampaignEvidenceRegistry reproduction, registry drift, rejection-event persistence, and interleaving writes. They remain NOT TESTED until the latest exact-head workflow concludes.

### Authorization crash-window hardening

The current implementation writes `TECT_X_TRANSITION_AUTHORIZATION_REQUESTED` before consuming a one-time approval and `TECT_X_TRANSITION_AUTHORIZATION_FAILED` if consumption is denied. The final transition event stores the consumed approval record and a signed full ApprovalRegistry recovery snapshot. Rejection events also preserve the current approval record and recovery snapshot when the host registry is available. Replay validates historical snapshots through the host-trust-root method `ApprovalRegistry.restore_verified_snapshot`, while comparing the specific approval record to the current registry state.

Replay also checks for unresolved authorization intents. `restore_approval_registry_from_session` reconstructs the latest signed approval state from append-only snapshots embedded in the ResearchEventStore and validates that successive snapshots extend the same approval audit chain. `recover_pending_tect_transitions` resumes an intent only when its approval remains ISSUED and the exact request, historical signed approval record, claim/evidence registry snapshot, and commit identity still match. Ordinary controller replay fails closed while any authorization intent remains unresolved. If the approval is terminal (CONSUMED, REVOKED, or EXPIRED) without a committed transition, recovery blocks and requires manual review plus a new independent approval; it never reuses a terminal approval.

The failure-injection suite now covers both sides of the authorization boundary: (a) interruption before consume leaves a durable ISSUED intent that can be resumed after restoring the approval snapshot; (b) interruption after consume records a consumed approval snapshot and blocks reuse, requiring manual review and a new approval. These tests are authored; exact-head CI remains pending.


### Current recovery semantics and residuals

- `restore_approval_registry_from_session` is a recovery primitive, not key custody. The host supplies the signing key, identity authorization callback, and clock policy.
- `recover_pending_tect_transitions` is permitted to resume only a still-ISSUED approval from a verified durable intent. A terminal approval is never reused.
- A hard process loss after the in-memory consume but before any durable terminal snapshot is inherently ambiguous. The event journal's last durable snapshot remains ISSUED; the host must use that journal as the authority and preserve the original process/host incident for audit. If an external approval ledger independently persisted consumption, its state must be reconciled before resumption; this adapter does not atomically transact with an external approval service.
- CampaignEvidenceRegistry remains caller-managed. Its exact digest is pinned and revalidated, but cross-store atomic commit and long-term registry snapshot archival remain open.
- No Rust-native TECT event lifecycle or Lean refinement proof is claimed by this Python integration slice.

### Explicit recovery API

`restore_approval_registry_from_session` rebuilds the latest host-verified ApprovalRegistry snapshot from the signed snapshots retained in the ResearchEventStore session, checking that successive snapshots form an append-only event sequence. `recover_pending_tect_transitions` resumes only intents whose approval remains ISSUED and whose request/snapshot bindings still validate. It refuses terminal approvals and never reuses a consumed approval. This gives a defined recovery path for interruption before consumption while preserving manual reconciliation for the consumed-but-uncommitted crash window.

- **Provenance gate:** both durable proposal and transition events now require exact lowercase 40-character commit SHA; rejected attempts without provenance are appended as negative-result records.

### Scoped executable event catalog

Added `MODULE_13_EVENT_CATALOG.json` and `MODULE_13_EVENT_CATALOG.schema.json`, plus `scripts/validate_module13_event_catalog.py`. The six local event IDs M13-TECT-001 through M13-TECT-006 map proposals, final transitions, authorization intents, authorization failures, rejected transitions, and rejected proposals. The validator checks the JSON Schema, unique IDs/types, and exact agreement with the executable `EVENT_SCOPE_IDS` mapping.

The canonical `EVENTUALITY_CATALOG.json` remains the E001–E160 registry and is not forked or silently expanded. `EVENT_SCHEMA.json` now permits optional `event_scope_id`, `classification_status`, `investigation_required`, `assessment_event_digest`, and `candidate_occurrence_ids` fields. Every TECT record still carries canonical `event_id=UNCLASSIFIED` and requires taxonomy investigation until mapped into E001–E160. Each ResearchEventStore payload contains an `event_record` projection validated against EVENT_SCHEMA.

### Input and experiment provenance binding

For SUPPORTED/REPRODUCED transitions, the adapter now resolves the unique prior `CNF_INPUT_ASSESSMENT_RECORDED` event referenced by the evidence-review request. It verifies the assessment is candidate-only, that evidence promotion remains unauthorized, and that its SHA-256 input digest is valid. The durable TECT event and signed approval envelope carry the assessment ID as `experiment_id`, exact assessment event digest, input SHA-256, and selected candidate occurrence IDs; replay repeats the assessment-event and occurrence-membership checks. The EVENT_SCHEMA projection is validated in the focused regression suite.

- **Orphan-event defense:** replay requires exactly one prior authorization-intent event for every committed TECT transition and verifies the intent's request, claim, action, evidence, registry digest, commit SHA, and signed snapshot. Authorization-failure events likewise require a matching prior intent and a verifiable historical approval snapshot. Ordinary replay blocks unresolved intents; only the explicit recovery API may process an ISSUED intent.

### Audit-lineage linkages

Final transition events and authorization-failure events carry `supersedes` references to their authorization-intent event. Rejected attempts that relate to an existing intent also link to that intent. This preserves the chain from request → authorization intent → consumed/failed approval → final/rejected disposition without rewriting the original event.

- **Candidate-to-input binding:** the approval envelope and durable intent now bind the exact assessment event digest, input SHA-256, and selected candidate occurrence IDs. Transition recording and replay require the review request's assessment digest to match the unique prior assessment event and require every selected occurrence to belong to that assessment. Substitution of the assessment digest, input digest, or candidate IDs is rejected.

### Reproduction-to-input binding

A `REPRODUCED` decision now requires both the CampaignExecutionRecord's execution configuration and its independent `ReproductionArtifact` to carry the same `input_digest` as the exact candidate-only CNF assessment bound by the review request. Replay repeats this comparison. A valid independent reproduction of a different input is rejected; the campaign must match both the claim/evidence dependencies and the exact input digest.

### Scope limitation

This Module 13 slice implements the durable TECT proposal/review/approval/supported/reproduced decision projection and its exception/recovery events. It does not implement the entire end-to-end experiment lifecycle `CREATED → INPUT_VALIDATED → EXECUTING → OUTCOME_CAPTURED → INDEPENDENTLY_VERIFIED → INDEPENDENTLY_REPRODUCED → GOVERNED → CLOSED`, nor every listed exception state. Those remain separate system-level obligations; this PR must not be represented as completing the universal runtime lifecycle.

The independent `ReproductionArtifact` itself must also carry the same `input_digest`; the CampaignEvidenceRegistry validates it against the campaign configuration, and TECT transition/replay compares both against the reviewed assessment digest. A matching claim/evidence ID without matching reproduction input is insufficient.

- **Independent reproduction input binding:** `ReproductionArtifact` now carries an optional SHA-256 input digest for backward compatibility. TECT `REPRODUCED` requires both the campaign execution configuration and the independent reproduction artifact to carry the exact assessment input digest; registry validation rejects conflicting digests. A missing independent reproduction digest blocks TECT promotion.


### Exact-head verification and coverage disposition

The focused workflow `52443880180` completed **SUCCESS** at exact source commit `7f04931f1f2dd2efcfba7514b942a8bc4e5fa729`. It ran the lifecycle and existing persistence regression suites, validated all six scoped Module 13 event types against their executable ID map, and passed Ruff.

- Event-row disposition in the Module 13 eventuality matrix: **13 PASS / 2 BLOCKED**.
- BLOCKED rows: M13-08 (requester identity and complete role-policy authority), M13-09 (atomic cross-store consistency with CampaignEvidenceRegistry/external approval authority), M13-13 (additional explicit orphan/duplicate authorization-intent fault-injection cases).
- Local catalog mapping: **6/6** scoped event types map to stable M13 event-scope IDs. Canonical E001–E160 classification remains **0/6** because the TECT-local event types remain explicitly UNCLASSIFIED pending taxonomy review.
- Six-dimensional coverage is not yet numerically measured. The repository lacks a verified per-event-to-dimension mapping for all 15 rows; detection, handling, evidence, recovery, and governance numerators are therefore withheld rather than inferred from documentation or aggregate test success. No aggregate (C_\Omega) is reported.
- The broader push-triggered `ci.yml` and `curriculum-evidence.yml` runs on the same source commit failed with empty job listings and no logs. Their cause remains UNKNOWN; they are not counted as passes or attributed to the Module 13 implementation.
- Independent exact-SHA reproduction of the TECT adapter and Lean refinement proof remain NOT PERFORMED. The focused CI run is regression evidence, not independent reproduction or formal proof.

**Module 13 remains IN PROGRESS.** The focused source-level acceptance gates pass, but the blocked rows and unmeasured six-dimensional coverage prevent module completion.

- **M13-13 closure evidence:** exact-head workflow `52444424740` at `7b50bc0ac151c69071fb43dd3e6f1a08679c0f27` passed orphan authorization-failure rejection and duplicate authorization-intent replay rejection tests, plus catalog validation and Ruff.


### PR #1038 exact-head full-suite import-path repair — 2026-12-29

- **Observed baseline:** PR #1038 head `2dce94f1a9644c822ffcad13176e5a0ad51b1388`; branch `feat/module-13-durable-e001-e020-lifecycle`; current `main` is an ancestor and the branch is 234 commits ahead / 0 behind. No additional main synchronization is required.
- **Dedicated lifecycle evidence:** Module 13 workflow run `52485333574` passed all steps (focused persistence/lifecycle pytest, scoped catalog-to-runtime mapping, and Ruff).
- **Observed full-suite failure:** W8.6 run `52485333534`, job `162372110991`, failed during pytest collection when the console-script invocation `pytest -q` could not import root-level namespace packages `tools` and `scripts`. Both target modules exist in the repository. This is an import-path configuration defect, not a Module 13 assertion failure.
- **Repair hypothesis:** Set pytest's explicit repository root `pythonpath = ["."]` in `[tool.pytest.ini_options]`, and add a regression test importing the exact modules named by the failing collection trace.
- **Additional cleanup:** Remove the duplicated identical `EVENT_SCOPE_IDS` assignment; retain one authoritative mapping and the existing catalog equality validator.
- **Implementation:** `pyproject.toml`, `src/imia/tect_event_lifecycle.py`, and `tests/test_repository_import_path.py` updated. This is IMPLEMENTED only; exact-head CI is PENDING.
- **Independent reproduction:** NOT PERFORMED. **Formal refinement:** NOT PROVED. **Scientific claim:** none.
- **Governance:** Keep PR draft and unmerged until exact-head focused and full-suite workflows complete and their logs are inspected. Preserve the failed run above as negative evidence.
