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
