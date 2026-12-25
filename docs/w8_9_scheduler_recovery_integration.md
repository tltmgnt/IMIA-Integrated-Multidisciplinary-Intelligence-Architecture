# W8.9 — Mainline Scheduler Recovery Integration

## Scope

The mainline `ResearchSessionRecovery` now optionally checkpoints an
`AdaptiveResearchScheduler` alongside the session and learning-ledger snapshots.
The scheduler checkpoint is stored in the same SQLite database, bound to the
session checkpoint's event count and event-chain head, and protected by a
canonical SHA-256 payload digest.

## Recovery contract

- Scheduler restoration is opt-in by presence of a scheduler checkpoint.
- The scheduler snapshot validates schema, task identity and sequence, dependency
  graph acyclicity, task states, attempts, event hash chain, reservations, and
  resource-capacity totals.
- Restored scheduled/running/cancellation-requested tasks are marked
  `recovery_required`; the scheduler does not dispatch work.
- Starting, completing, or failing an interrupted task is blocked until the host
  explicitly calls `recover_interrupted` with observed cost, a reason, and
  retry policy.
- Scheduler data is returned as a restored scheduler object in the recovery
  result; callers remain responsible for applying host policy before resuming.

## Limitations

The scheduler snapshot digest is an integrity check against accidental or
partial corruption, not an external signature against an attacker able to rewrite
the SQLite database and recompute hashes. Scheduler events are independently
hash-chained but are not cryptographically bound to the research event chain
beyond the checkpoint's event-head binding. This integration does not restore
external worker processes or prove whether an interrupted external effect
completed. Human/host reconciliation is required before retry.

## Validation

Focused tests cover fresh-engine recovery, inert handling of interrupted tasks,
explicit interruption reconciliation, tampered checkpoint rejection, and
incomplete resource-reservation rejection. These are software-state integrity
tests, not mathematical proof or evidence that external side effects did or did
not occur.
