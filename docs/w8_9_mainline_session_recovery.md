# W8.9 — Mainline Research Session Recovery

## Scope

`ResearchSessionRecovery` checkpoints and restores the in-memory `ResearchSession` used by the mainline `OpenEndedResearchOrchestrator`. A checkpoint is bound to the durable event store's verified event count and hash-chain head. Restore re-verifies the complete event history and rejects missing, stale, malformed, or digest-inconsistent checkpoints.

This document records the initial W8.9 session-only recovery scope. Later W8 milestones extended the recovery bundle to include optional scheduler, learning-ledger, and approval-registry checkpoints. The current implementation and their acceptance boundaries are documented in:

- [W8.9 scheduler recovery integration](w8_9_scheduler_recovery_integration.md)
- [W8.10 learning-ledger recovery](w8_10_learning_ledger_recovery.md)
- [W8.11 learning-session recovery](w8_11_learning_session_recovery.md)
- [W8.12 durable approval-registry recovery](w8_12_durable_approval_registry_recovery.md)
- [W8.13 approval-session recovery](w8_13_approval_session_recovery.md)
- [W8.29 registry-backed worker receipt trust](W8.29-registry-backed-worker-receipt-trust.md)
- [W8.31 explicit checkpoint schema migration](W8.31-explicit-checkpoint-schema-migration.md)
- [W8.32 recovery artifact reconciliation](W8.32-recovery-artifact-reconciliation.md)
- [W8.34 priority approval fresh-process recovery](W8.34-priority-approval-fresh-process-recovery.md)

Do not interpret the historical W8.9 limitation below as describing the current main-branch recovery bundle.

## Usage

```python
from imia.open_ended_research_orchestrator import OpenEndedResearchOrchestrator
from imia.research_event_store import ResearchEventStore
from imia.research_session_recovery import ResearchSessionRecovery

events = ResearchEventStore("research.sqlite3")
engine = OpenEndedResearchOrchestrator({"EXPLORE": explore_adapter}, event_store=events)
recovery = ResearchSessionRecovery(events)

engine.create_session("study-1", ["initial question"])
engine.run("study-1", max_cycles=2)
recovery.checkpoint(engine, "study-1")

# In a new process, create a new engine with explicitly supplied adapters.
new_events = ResearchEventStore("research.sqlite3")
new_engine = OpenEndedResearchOrchestrator({"EXPLORE": explore_adapter}, event_store=new_events)
restored = ResearchSessionRecovery(new_events).restore(new_engine, "study-1")
# Explicitly resume only after the host chooses to call run().
```

## Safety and assurance boundaries

- Restore does not call an adapter, dispatch a queued action, or replay an external effect.
- A checkpoint captured in `RUNNING` state is restored inertly; interrupted scheduler tasks require explicit reconciliation and host authorization before a later start.
- Restore appends `SESSION_RECOVERED_INERT` to the durable event chain before returning.
- The caller must explicitly invoke the appropriate host-authorized continuation path to resume work.
- Scheduler, learning-ledger, and approval-registry recovery are optional components of the recovery bundle. A component omitted from checkpoint creation is not inferred or reconstructed from unrelated event text. Callers must inspect the restore result and must not assume an omitted component was restored.
- The checkpoint digest detects inconsistent payload changes, while event-chain bindings detect stale checkpoints and event-history changes. Digests and hash chains stored in the same database are not external signatures or protection against a privileged writer who can rewrite the database and recompute all hashes.
- Worker receipt signatures authenticate receipt bytes under the enrolled key trust boundary; they do not independently prove real-world worker identity or external-effect truth. Registry lookup and receipt acceptance currently have a documented point-in-time revocation boundary, not a cross-store linearizable transaction.
- Event-store integrity is not source authenticity, measurement validity, scientific truth, or mathematical proof.

## Validation

The focused tests cover fresh-engine restoration, inert recovery, explicit later resumption, interrupted `RUNNING` state, stale checkpoints, malformed/tampered payloads, and missing or duplicate live sessions. Later W8 tests extend coverage to component recovery, approval lifecycle binding, artifact reconciliation, repeated restores, OS-process scheduler recovery, and selected negative restore boundaries.

The OS-process test specifically exercises the scheduler recovery/continuation path in independent Python subprocesses. It should not be described as a single subprocess test of every session, learning, approval, scheduler, and artifact component together. See the W8.37 acceptance evidence audit for the remaining integrated acceptance gap.

Passing software tests establish only the tested software behavior. They do not prove real-world approver identity, external effect outcomes, distributed atomicity, source authenticity, or scientific/mathematical correctness.
