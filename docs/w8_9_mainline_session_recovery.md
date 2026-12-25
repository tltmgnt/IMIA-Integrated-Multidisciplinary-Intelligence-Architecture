# W8.9 — Mainline Research Session Recovery

## Scope

`ResearchSessionRecovery` checkpoints and restores the in-memory `ResearchSession` used by the mainline `OpenEndedResearchOrchestrator`. A checkpoint is bound to the durable event store's verified event count and hash-chain head. Restore re-verifies the complete event history and rejects missing, stale, malformed, or digest-inconsistent checkpoints.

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
- A checkpoint captured in `RUNNING` state is restored as `PAUSED`.
- Restore appends `SESSION_RECOVERED_INERT` to the durable event chain before returning.
- The caller must explicitly invoke `run()` to resume queued research.
- This implementation restores only the mainline `ResearchSession` fields and event history. Research-learning ledgers, approval registries, and scheduler state are explicitly not restored. Their absence is reported in the restore result; callers must not infer otherwise.
- The checkpoint digest detects inconsistent payload changes, while the event-chain binding detects stale checkpoints and event-history changes. A digest stored in the same database is not an external signature or protection against an attacker who can rewrite the entire database and recompute all hashes.
- Event-store integrity is not source authenticity, measurement validity, scientific truth, or mathematical proof.

## Validation

The focused tests cover fresh-engine restoration, inert recovery, explicit later resumption, interrupted `RUNNING` state, stale checkpoints, malformed/tampered payloads, and missing or duplicate live sessions. The full repository test and assurance workflows remain required before this milestone is considered validated.