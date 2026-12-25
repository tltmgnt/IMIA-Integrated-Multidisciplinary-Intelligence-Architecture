# W8.11 — Session and learning-ledger recovery integration

## Contract

`ResearchSessionRecovery.checkpoint(..., learning_ledger=ledger)` writes the mainline session checkpoint and an optional learning-ledger snapshot into the same SQLite database transaction. Both records are bound to the same verified event count and event-chain head. The learning snapshot has its own digest and schema marker.

`restore(..., evidence_verifier=..., approval_validator=...)` validates the session checkpoint and, when present, validates and reconstructs the learning ledger before installing the recovered session in the orchestrator. The evidence verifier is rerun. If no verifier is supplied, historical evidence is downgraded to unverified. Priority overrides remain inert unless an external approval authority validates every review record.

## Atomicity boundary

The session checkpoint row and learning-ledger checkpoint row are committed atomically with each other using one SQLite transaction. They are not an atomic transaction with preceding event appends, external artifact storage, or a remote approval authority. The event count/head binding detects an event chain that changed after checkpoint creation. Callers must keep referenced evidence artifacts durable and supply a current verifier and approval authority at restore time.

## Safety

Restore remains inert: adapters are not dispatched and external effects are not replayed. A checkpoint with invalid learning-ledger data fails before the recovered session is installed. A session checkpoint made without a learning ledger removes any previous ledger checkpoint for that session, preventing stale ledger state from being silently paired with a newer session state.

## Non-claims

Digests establish consistency with stored bytes, not source authenticity or scientific truth. A successful software test or evidence-verifier callback does not prove a mathematical claim. Approval state and signing keys are never restored from the learning-ledger snapshot; scheduler state remains out of scope.
