# W3.19 — Evidence-Reconciled Research Continuation

## Purpose

W3.19 reconciles persisted computational task states with retained campaign
results after interruption. It distinguishes a task still marked RUNNING with
no retained result, a retained result whose task status was not committed,
consistent terminal task/result pairs, missing results, and duplicate-result
conditions.

## API

- `reconcile_campaign_execution(campaign)` returns a read-only report. It
  does not mutate the campaign or infer whether an external process completed.
- `resolve_interrupted_task(...)` applies one explicit operator decision:
  - `CONFIRM_NOT_EXECUTED`: release the RUNNING reservation and requeue only
    when no retained result exists.
  - `CONFIRM_RETAINED_RESULT`: commit the task's terminal status from one
    retained result and require an explicit actual-cost value.
  - `MARK_BLOCKED`: quarantine the task without claiming whether it ran.

Every resolution records the operator, decision, note, and retained-result
count in the ordered campaign event log. It does not execute or replay work.

## Duplicate execution protection

The campaign execution entry point refuses to execute a selected task if a
retained result already exists for that task. Duplicate retained results are
flagged for manual evidence investigation and cannot be reconciled by this API.

## Boundaries

- A missing retained result does not prove that an external process did not run.
  Only an explicit operator attestation can requeue that task.
- A retained computational result does not establish scientific truth or
  independent empirical replication.
- Cost values are operator-supplied accounting inputs.
- The event log remains campaign state; W3.17 digest checks detect accidental
  snapshot corruption but do not authenticate writers or make storage tamper-proof.
- No automatic retry, experiment replay, knowledge promotion, or policy activation.
