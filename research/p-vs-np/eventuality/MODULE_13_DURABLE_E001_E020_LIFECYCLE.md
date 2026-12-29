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

- This adapter records explicit actor-labelled decisions but **does not authenticate actor identity, roles, signatures, or approval authority**. A caller-supplied actor string is audit metadata, not proof of authorization.
- TECT lifecycle state is a replayable decision projection. It does not silently mutate `ProofRegistry` claim status.
- Event and evidence digests establish consistency/linkage, not source authenticity or resistance to an attacker able to rewrite the database and its integrity metadata.
- Candidate E001–E020 observations remain candidate-only. They are not automatically registered as evidence.
- A `SUPPORTED` or `REPRODUCED` TECT transition is an explicitly recorded lifecycle decision, not a mathematical proof or scientific-truth determination. Independent reproduction must have its own independently verified artifact and governance record; the current API only requires a nonempty reproduction-record reference at the TECT controller boundary.
- Atomicity is guaranteed per ResearchEventStore append. Registry state is caller-managed and not atomically snapshotted with the event store. Review requests pin registry/evidence digests so later mismatches can be detected by callers and future policy layers.

## Regression coverage authored

`tests/test_tect_event_lifecycle.py` covers:

- proposal and transition durability across store reopen;
- replay equivalence with the in-process projection;
- no silent ProofRegistry promotion;
- missing review request rejection;
- unresolved and empty evidence rejection;
- review request / claim mismatch rejection;
- reproduction-record requirement;
- duplicate proposal and illegal transition rejection;
- replay rejection of a governed transition without a matching review request.

These tests are **authored, not yet reported as passed**. Exact-head pytest, Ruff, existing event-store/ingest/controller regression suites, and hosted CI remain required.

## Acceptance gates still open

| Gate | Required evidence | Current status |
|---|---|---|
| G1 | Exact-head Python focused and full regression tests | PENDING |
| G2 | Ruff/static checks | PENDING |
| G3 | Failure injection for append interruption, concurrent writers, malformed/tampered review mappings, and registry drift | PARTIAL / PENDING |
| G4 | Independent reproduction from a clean checkout at exact SHA | PENDING |
| G5 | Actor authentication/role authorization and signed governance policy | NOT IMPLEMENTED |
| G6 | Durable registry snapshot/transactional cross-store consistency | NOT IMPLEMENTED |
| G7 | Formal refinement proof of Python projection and transition policy | NOT IMPLEMENTED |

## Coverage disposition

This increment closes an integration gap for durable TECT lifecycle event recording and replay. It does **not** establish that all E001–E020 classifier outputs have authoritative canonical handler mappings, all six eventuality coverage dimensions, or complete recovery and governance coverage. Do not mark E001–E020 or Module 13 complete until exact-head tests, adversarial checks, and independent reproduction pass. Do not change canonical registry rows to PASS based only on the existence of these adapter functions.


## Assurance hardening added after initial PR checks

The first exact-head CI run found that the focused pytest suite passed (49 tests at that earlier head), but Ruff failed because the new workflow linted unrelated pre-existing files with baseline lint findings. The workflow was narrowed to lint only the Module 13 adapter and its new tests; no existing source was auto-formatted or behavior-changed to conceal those findings.

The lifecycle was then hardened against three material gaps:

1. **Authenticated one-time transition approval:** the adapter now requires the existing `ApprovalRegistry`. It binds a canonical approval request to session, claim, action, requester, rationale digest, evidence IDs, reproduction record, review request, registry snapshot digest, and exact commit SHA. It checks the host authorization callback through `ApprovalRegistry.issue`, rejects self-approval, consumes the one-time approval, and stores the approval ID, request envelope/digest, signature, consumed time, and audit-valid marker in the event record. Replay requires the restored ApprovalRegistry and verifies the consumed record against the durable event.
2. **Independent reproduction authority:** `REPRODUCED` now requires a matching `CampaignExecutionRecord` in the existing `CampaignEvidenceRegistry`. The registry's `validate_campaign` must pass, including output/reproduction digest and payload agreement plus distinct implementation, operator, and environment identities. A caller-supplied string alone is no longer sufficient.
3. **Registry-drift and negative-result handling:** replay requires the current CampaignEvidenceRegistry snapshot and compares its digest, claim statement, evidence records, and campaign reproduction against the decision event. Rejected transition attempts append `TECT_X_TRANSITION_REJECTED` records with DEFER/FAILED/BLOCKED disposition rather than silently disappearing. These rejection records are not applied to the TECT claim projection.

TECT event records carry the existing EVENT_SCHEMA audit fields inside the ResearchEventStore payload. Because the new TECT event types do not yet have canonical E001–E160 mappings, they are explicitly marked `event_id=UNCLASSIFIED`, `classification_status=UNCLASSIFIED`, and `investigation_required=true`; they are not counted as canonical event coverage. Authorized transitions require a lowercase 40-character exact `commit_sha`. Proposal events may carry a null commit SHA and remain PENDING/UNVERIFIED.

### Remaining integration risks

- ApprovalRegistry is an existing in-memory authority with signed recovery snapshots. The host must securely retain its signing key, identity authorizer, and recovery snapshot; the TECT adapter does not itself provide key custody or durable approval-registry storage.
- Approval consumption precedes the ResearchEventStore append. If the append fails after approval consumption, the approval audit records a consumed-but-uncommitted authorization. Reconciliation is required; the approval must not be reused.
- The adapter does not atomically commit the CampaignEvidenceRegistry snapshot and ResearchEventStore event in one database transaction. It pins and revalidates the registry digest; a changed snapshot blocks replay.
- The host-provided `authorize_approver` callback and signing-key custody remain trust boundaries. The adapter cannot prove the host's identity source is correct.
- Failure-injection for crash between approval consumption and event append, signing-key rotation, approval revocation/expiry races, and concurrent approval consumption remains pending.
- The new event types remain UNCLASSIFIED in the canonical E001–E160 inventory pending formal taxonomy review.

Tests are authored for approval enforcement, recovered ApprovalRegistry replay, evidence/claim/review binding, CampaignEvidenceRegistry reproduction, registry drift, rejection-event persistence, and interleaving writes. They remain NOT TESTED until the latest exact-head workflow concludes.

### Authorization crash-window hardening

The current implementation now writes `TECT_X_TRANSITION_AUTHORIZATION_REQUESTED` before consuming a one-time approval and `TECT_X_TRANSITION_AUTHORIZATION_FAILED` if consumption is denied. The final transition event stores both the consumed approval record and its signed ApprovalRegistry recovery snapshot. Replay validates historical snapshots through the host-trust-root method `ApprovalRegistry.restore_verified_snapshot`, while comparing the approval record to the current registry state.

Replay also checks for unresolved authorization intents. An intent whose approval remains ISSUED may be resumed only when its complete request and approval-registry snapshot still match. An intent whose approval is already terminal (CONSUMED, REVOKED, or EXPIRED) but has no committed transition/failure event blocks replay with an explicit manual-recovery requirement. It is never silently interpreted as a completed TECT transition or retried with the same approval.

The append-interruption regression now injects failure after approval consumption, verifies that a rejection event retains the consumed approval snapshot, and asserts replay blocks pending manual reconciliation. This is test-authored; exact-head CI remains pending.
