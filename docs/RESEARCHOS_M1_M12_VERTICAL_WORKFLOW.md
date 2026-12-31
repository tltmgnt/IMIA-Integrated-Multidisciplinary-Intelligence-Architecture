# ResearchOS M1-M12 Vertical Workflow — First Integrated Slice

## Scope

This implementation composes existing IMIA components into one host-governed path:

1. Accept and fingerprint a research request.
2. Obtain a bounded agent proposal through an injected adapter.
3. Record the claim as TECT proposed → under review.
4. Seal and Ed25519-sign a proposal-evidence envelope; verify it against an explicitly supplied public-key trust anchor.
5. Obtain human approval bound to the exact request, proposal, and action.
6. Obtain a separate host authorization callback.
7. Execute the action only after both gates, with a deterministic idempotency key.
8. Persist each transition in the existing append-only, hash-chained ResearchEventStore.
9. Verify the event history and return an explicit assurance boundary.

## Security and epistemic boundaries

- Agent output is untrusted proposal data, never executable authority.
- Human approval and host authorization are separate callbacks.
- The executor receives a stable idempotency key and MUST deduplicate effects across retries.
- The signed attestation authenticates the signed envelope under the supplied public key. It does not establish key-owner identity, trusted time, host identity, independent reproduction, or scientific truth.
- TECT remains under_review; a signed proposal is not evidence that a scientific claim is true.
- A completed event means the configured action adapter reported completion, not that the underlying research claim was proven.
- The workflow fails closed on malformed proposals, invalid signatures, approval mismatch, authorization denial, and event-store integrity errors.

## Recovery semantics

The append-only store's identity/fingerprint contract makes repeated event writes idempotent and detects identity reuse with different content. A completed session replays from its durable ACTION_COMPLETED record without executing again. The action adapter must deduplicate the deterministic idempotency key because a process can fail after an external side effect but before its completion event is committed. The store's reconciliation API remains read-only and quarantines inconsistent histories; this module does not repair corrupted history.

## Validation

Focused tests cover approval denial, host authorization denial, signed-evidence ordering, successful gated execution, durable event verification, and completed-session replay. These tests validate this bounded software workflow only; they do not constitute independent reproduction or scientific proof.
