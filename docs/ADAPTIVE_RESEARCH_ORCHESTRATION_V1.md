# Adaptive open-ended research orchestration v1

Schema: \`imia.adaptive-research-plan.v1\`

## Purpose

Provide a deterministic, inspectable research queue that can expand as investigations
produce new questions. Research tasks may be created from positive, negative,
contradictory, failed or inconclusive outcomes. Evidence status is preserved as
metadata and is not a prerequisite for creating or scheduling exploratory follow-up.

## Capabilities

- Represent research tasks with stable IDs, question, type, priority, estimated cost,
  parent task and epistemic state.
- Select queued work by descending priority, then insertion sequence and task ID.
- Apply an explicit cumulative resource budget, reserve estimates for running tasks, and reconcile reservations against actual cost.
- Record completed and failed task outcomes without deleting failed work.
- Add explicitly proposed follow-up tasks and retain parent-child lineage.
- Preserve the declared evidence state of follow-up tasks.
- Return explicit invalid-plan, budget-exhausted and empty-queue decisions.

## Separation of concerns

This module schedules research work; it does not establish the scientific validity
of task outcomes, execute arbitrary experiments, authenticate evidence, promote
claims, or override external safety/security/approval controls. Follow-up suggestions
are supplied by a caller; the module does not claim that autonomous discovery or
a live model generated them.

The orchestration module is intentionally independent of the W3.9 policy module
because W3.9 remains a separate unmerged draft at the time of implementation.
Integration should occur after its API is merged and reviewed.

## Validation

Regression tests cover deterministic priority selection, budget handling, failed
outcome preservation, follow-up creation from contradictory evidence, parent links,
duplicate IDs, invalid transitions and empty queues.
