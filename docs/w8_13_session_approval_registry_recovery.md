# W8.13 — Session Approval-Registry Recovery

## Integration

`ResearchSessionRecovery` can now checkpoint an `ApprovalRegistry` in the same
SQLite transaction as the session, scheduler, and learning-ledger snapshots.
The snapshot is bound to the session event-chain count and head digest and also
retains the registry's own HMAC-protected recovery envelope.

## Trust boundary

The signing key is never serialized. Restoring a session with an approval
checkpoint requires the host to supply both the original signing key and an
approver-authorization callback. An optional host clock can be supplied for
deterministic expiry handling. Missing host trust inputs fail closed before the
session is installed in the orchestrator.

The registry's lifecycle is restored exactly: consumed, revoked, and expired
approvals are not reactivated. All recovered components are also grouped in a
`RecoveredResearchSession` value with the session, scheduler, learning ledger,
and approval registry. The bundle is explicitly marked `RECOVERED_INERT` and
requires host authorization before any resumed execution. Legacy individual
result keys remain available for compatibility. This change does not grant
approvals or resume external actions.

## Validation

Tests cover successful consumed-approval restoration, refusal without host
trust inputs, tampered checkpoint rejection, deletion of a prior approval
snapshot when checkpointing without a registry, and coherent multi-component
recovery with an interrupted scheduler task remaining inert. Software tests validate
persistence and lifecycle behavior; they do not prove that an external action
did or did not occur during a crash.


## W8.14 — Atomic recovery publication

The recovery event is durably appended to the event store before the reconstructed
session is published in the orchestrator's live session map. If the durable append
fails, restore propagates the storage error and leaves no partially installed
session visible. The regression test injects an event-store write failure and
checks both the in-memory session map and durable event history remain unchanged.


## W8.14 — Repeatable restore and crash consistency

A successful restore appends `SESSION_RECOVERED_INERT`. The append and advancement
of the session, scheduler, learning-ledger, and approval checkpoint event-head
bindings now occur in one SQLite `BEGIN IMMEDIATE` transaction. This prevents
the first restore from making the checkpoint stale for a subsequent process
restart. The recovered in-memory session is updated only after the transaction
commits.

A regression test performs two sequential restores using newly constructed
stores and orchestrators. A failure-injection test verifies that a failed
recovery-event transaction does not publish a partial session or alter the
event history.


## W8.15 — Repeat restore of the complete recovery bundle

The repeated fresh-process restore regression now checkpoints a session together
with scheduler state, the learning ledger, and the approval registry, then restores
the complete bundle in two successive new orchestrators. The second restore must
preserve the scheduler's explicit-recovery requirement, learning-ledger snapshot,
and consumed approval lifecycle. Both restores remain inert: no adapter dispatch
or external-effect replay is permitted. This is a persistence/recovery software
invariant, not evidence of scientific validity or proof about external events.


## W8.16 — Concurrent checkpoint and restore snapshot consistency

Checkpoint serialization may occur before the SQLite write transaction, so the
writer now rechecks the session event-store head after acquiring
`BEGIN IMMEDIATE`. If another writer advanced the event chain while snapshots
were being prepared, checkpointing fails closed and writes no checkpoint rows.

Restore now reads the session, scheduler, learning-ledger, and approval-registry
checkpoint rows inside one explicit SQLite read transaction. This prevents a
concurrent checkpoint commit from mixing components from different checkpoint
generations. The existing event-count/head binding checks remain in force.

A race-injection regression advances the event chain during scheduler snapshot
creation and verifies that the checkpoint is rejected without publishing stale
checkpoint data. These are database concurrency and persistence guarantees;
they do not establish scientific validity or mathematical proof.


## W8.17 — Scheduler snapshot and mutation synchronization

The adaptive research scheduler now serializes public state-changing operations,
resource summaries, task snapshots, audit checks, and complete snapshots through
a re-entrant lock. Nested scheduler operations remain safe because the lock is
re-entrant. This prevents a checkpoint snapshot from iterating task, reservation,
or event collections while another thread mutates them, and ensures the
serialized scheduler state represents one in-process critical section.

A deterministic threaded regression pauses snapshot construction while another
thread attempts to schedule work. It verifies that the snapshot captures the
pre-mutation task state and that scheduling completes only after snapshot
construction exits its critical section.

This protects in-process scheduler consistency. It does not coordinate separate
processes sharing a scheduler object through unsupported means, and it does not
establish scientific validity or mathematical proof.


## W8.18 — Read-only scheduler state inspection

Scheduler state is now held in private collections. The compatibility inspection
properties `tasks`, `reservations`, and `events` return detached snapshots:
mapping views cannot be structurally modified, reservation records are read-only,
task records are detached copies, and event history is a detached tuple. Mutating
an inspected task or event therefore cannot alter scheduler state or its hash
chain. State transitions remain available through the scheduler's synchronized
methods.

Regression coverage attempts collection mutation, nested reservation mutation,
task-record mutation, and event tampering, then verifies the live task state,
snapshot, and audit chain remain unchanged. This boundary protects callers using
the public inspection properties; Python callers deliberately reaching into
private attributes remain outside the supported API contract. These tests do not
establish mathematical proof or scientific validity.



## W8.19 — Explicit interrupted-task resume authorization

A recovered scheduler task marked `recovery_required` can now be resolved through
`RecoveredResearchSession.authorize_interrupted_task_resume`. The operation
requires two independent host callbacks: one must affirm the current policy
decision and one must affirm approval validity. Both must return the literal
boolean `True`; missing callbacks, false decisions, and non-boolean results fail
closed before scheduler state changes.

After both gates pass, the scheduler records the interrupted attempt as resolved,
accounts for host-reported actual cost, and performs a fresh scheduling pass using
the caller-supplied available budget. Capacity and reservation constraints are
therefore re-evaluated rather than replayed from the pre-crash reservation. The
method returns whether the task was reserved, but never starts the task, dispatches
an adapter, or replays an external effect. Starting work remains a separate,
explicit worker action.

The host callbacks are trust boundaries: this API does not independently establish
the correctness of a policy engine, the authenticity of an approval, or whether an
external effect occurred before the crash. The host must bind its checks to the
specific task and current request context. Software tests verify gate ordering,
fail-closed denial, re-reservation, and non-dispatch behavior; they do not prove
external-world outcomes.
