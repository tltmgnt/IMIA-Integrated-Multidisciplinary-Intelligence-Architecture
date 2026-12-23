# Autonomous research campaign controller v1

Schema: `imia.research-campaign-cycle.v1`

## Purpose

W3.16 composes existing IMIA components into one deterministic, bounded
campaign-cycle controller. A caller registers a research question and supplies
explicit experiment-design candidates. The controller ranks eligible candidates,
enqueues the selected experiment, asks the existing budget-aware scheduler for
the next task, executes only when the selected task is the experiment it just
enqueued, replays the existing experiment record, and evaluates the result.

## Cycle

1. Validate campaign identity, research question, plan and candidate records.
2. Rank caller-supplied candidates with W3.13's declared heuristic.
3. Enqueue the selected candidate into the W3.10/W3.12 adaptive research queue.
4. Reserve budget and request deterministic scheduling.
5. If existing higher-priority work wins, return
   `DEFERRED_BY_EXISTING_QUEUE_PRIORITY`; do not execute another task.
6. Execute and replay through the bounded W3.12 computational experiment engine.
7. Evaluate the observed outcome using W3.14; a probability forecast is optional
   and must be explicitly supplied.
8. If paired policy benchmark observations are supplied, submit them to W3.15.
   A pass remains `ELIGIBLE_FOR_INDEPENDENT_REVIEW`, never activation.

## Research and governance boundaries

- Research questions and experiment candidates are caller-registered; this
  version does not autonomously invent or validate scientific hypotheses.
- Execution is limited to the existing deterministic bounded-integer engine.
  No arbitrary Python, external APIs, physical/laboratory experiments or
  unbounded execution are enabled.
- Heuristic design scores are not probabilities or measured information gain.
- Missing forecasts remain non-evaluable; negative and failed outcomes remain
  recorded in the task plan and execution record.
- Policy comparison is optional and uses W3.15's paired TRAIN/HOLDOUT gate.
- No policy activation, automatic model update, knowledge promotion, or claim
  acceptance occurs.
- Same-runtime replay is not independent reproduction; computational support
  is scoped to the encoded finite problem and its assumptions.

## Output

The cycle record includes ranking, scheduling decision, execution/replay result,
evaluation record, optional policy-review result and final task-plan snapshot.
Statuses explicitly distinguish no eligible experiment, queue deferral,
budget exhaustion and completed execution/evaluation.

## Validation

Five regression tests are authored for end-to-end execution/replay/evaluation,
queue-priority deferral, no eligible experiment, incomplete policy-gate inputs,
and duplicate forecast rejection. Test execution and CI evidence must be
reported separately; authored tests are not proof of correctness.
