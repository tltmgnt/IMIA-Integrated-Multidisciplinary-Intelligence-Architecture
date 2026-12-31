# ResearchOS M1-M12 Vertical Workflow — Durable Action Recovery

## Workflow

1. Accept and fingerprint a research request.
2. Obtain and durably record an untrusted agent proposal.
3. Record TECT disposition as UNDER_REVIEW.
4. Sign and verify a proposal-evidence envelope using the configured trust anchor.
5. Obtain human approval bound to the exact request, proposal, and action.
6. Re-evaluate host authorization on every execution attempt, including after restart.
7. Commit ACTION_INTENT_RECORDED before crossing the external side-effect boundary.
8. Execute through an adapter using a deterministic idempotency key.
9. Revalidate the adapter capability contract through host-controlled policy, requiring atomic idempotency and original-result replay before any action intent is appended.\n10. Record ACTION_COMPLETED, or ACTION_OUTCOME_UNKNOWN when the adapter raises; both records carry the same monotonically increasing attempt number.
11. On restart, reuse the persisted proposal and approval, revalidate authorization and adapter capability policy, and retry with the same idempotency key while assigning a new append-only attempt identity.

## Recovery and delivery guarantees

The workflow provides a durable intent record and at-least-once invocation of the action adapter after an uncertain outcome. It does **not** provide exactly-once external side effects by itself. The action adapter must atomically deduplicate the deterministic idempotency key and return the original result for repeated calls. If the external system cannot provide that contract, the workflow must remain operationally blocked for manual reconciliation rather than claiming exactly-once behavior.

A hard process/host crash after an external side effect but before ACTION_COMPLETED may leave ACTION_INTENT_RECORDED without ACTION_OUTCOME_UNKNOWN. The next run retries the same adapter key under a new attempt number. A caught adapter exception produces ACTION_OUTCOME_UNKNOWN linked to that attempt. Repeated failures retain separate intent/outcome records, even when exception classes differ. Both paths preserve the same proposal and approval and require fresh host authorization. Legacy pre-attempt-number intent and outcome records are accepted only with their exact original per-event identities and matching stable key; a single legacy intent/outcome pair is treated as attempt 1, and the next attempt is numbered 2. Historical records are never rewritten.

Event history is verified before recovery. Corrupt or inconsistent history fails closed; this workflow does not rewrite, truncate, or repair append-only records.

## Epistemic and security boundaries

- Agent output is untrusted proposal data, never executable authority.
- Human approval and host authorization are independent gates.
- Signatures authenticate the signed bytes under the configured public key; they do not establish key-owner identity, trusted time, host identity, independent reproduction, or scientific truth.
- TECT remains UNDER_REVIEW. Action completion is not claim verification.
- A successful test validates the bounded software contract, not scientific correctness or exactly-once external delivery independent of adapter behavior.

## Validation

Tests cover approval and authorization denial, signed evidence ordering, action intent ordering, completed-session replay, restart after uncertain external effect, distinct audit identities for repeated failures, stable idempotency-key reuse, proposal/approval reuse, and authorization revalidation.

## Action retry ledger invariants and local eventuality overlay

The component-local overlay is `research/p-vs-np/eventuality/RESEARCHOS_VERTICAL_WORKFLOW_EVENTUALITY.json`, validated by its adjacent Draft 2020-12 schema. Its RVO-001–RVO-012 identifiers are local occurrence classes, not canonical E001–E160 assignments. They remain UNCLASSIFIED pending taxonomy review.

Each caught adapter exception and each invalid/non-canonical adapter result is recorded as ACTION_OUTCOME_UNKNOWN under the same attempt identity as its durable intent. Every retry receives a monotonically increasing attempt number and a distinct append-only identity. ACTION_COMPLETED carries the attempt number and stable idempotency key. A hard interruption may leave an intent without an outcome; the next attempt preserves that original record.

Before retry, the workflow validates contiguous unique intent attempt numbers, requires each uncertain outcome to match its corresponding intent identity, and rejects any idempotency-key drift across attempts. Malformed, duplicate, gapped, orphaned, mismatched, or key-drifted attempt history blocks execution. ResearchEventStore hash-chain corruption fails closed before any adapter call.

This remains at-least-once adapter invocation. Exactly-once external effects require the adapter to atomically deduplicate the stable key and return the original result. Adapter capability is not inferred from a successful test.


## Host-enforced adapter capability contract

Every workflow instance must provide a canonical capability descriptor and a host-controlled verifier. The descriptor identifies the adapter and contract version and declares atomic idempotency plus original-result replay. A declaration by itself is not trusted: the host verifier must return exactly `True`. Missing capabilities, verifier exceptions, verifier denial, or descriptor drift across recovery block before a new action intent or external invocation. The verifier is re-evaluated on each attempt/restart. This establishes a host policy gate, not independent proof that a third-party adapter behaves correctly; conformance still requires adapter-specific contract tests and operational audit.

## Runtime unclassified-event recorder

`record_unclassified_event` appends the raw JSON event, diagnostic, source, exact commit SHA, optional artifact digest, prior/proposed state, and a host-reported observation time explicitly marked untrusted. It never guesses a canonical E001–E160 mapping. A session containing such an event is blocked from dependent execution pending governed classification/disposition. If durable append fails, the recorder raises an explicit evidence-loss block. The caller must retain and resubmit the observation after storage recovery; the workflow does not claim it was persisted.

RVO-001–RVO-012 remain component-local and UNCLASSIFIED pending taxonomy authority. Tests do not confer canonical classification or scientific truth.
