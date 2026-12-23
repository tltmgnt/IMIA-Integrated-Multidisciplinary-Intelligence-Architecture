# Adaptive computational experiment integration v1

Schema: `imia.adaptive-experiment-result.v1`

## Purpose

Connect the W3.10 adaptive research queue and W3.11 research-engine integration
to the repository's existing `imia.experiment` deterministic record/replay
implementation. This is an adapter to an existing bounded engine, not a new
general-purpose experiment executor.

## Flow

1. A caller declares a `ComputationalExperimentSpec` with a research question,
   a bounded integer optimization problem, a maximum state count, software
   version, optional caller-supplied environment metadata and estimated cost.
2. `enqueue_computational_experiment` adds a queued
   `COMPUTATIONAL_EXPERIMENT` task to the adaptive plan.
3. The existing scheduler selects the task and reserves its estimated budget.
4. `execute_computational_experiment` requires the task to be RUNNING, calls
   `imia.experiment.create_experiment_record`, and immediately calls
   `replay_experiment` on the retained record.
5. The adapter records the task outcome, actual cost and outcome note in the
   adaptive plan. Caller-proposed follow-up tasks retain parent lineage.

## Result states

- `REPRODUCED_FEASIBLE_CANDIDATE`: the bounded workflow returned a candidate
  and deterministic replay matched.
- `REPRODUCED_NO_FEASIBLE_CANDIDATE`: replay matched a no-feasible-solution
  result in the encoded finite search space. This is a scoped negative
  computational result, not a scientific disproof.
- `EXECUTION_FAILED`: the existing workflow rejected the declared problem or
  its execution budget. The task is retained as FAILED.
- `REPLAY_INVALID` / `REPLAY_DIVERGED`: replay integrity or output agreement
  failed; the task is retained as FAILED.

A completed computational task does not promote knowledge. Candidate
verification rechecks encoded arithmetic and global optimality only within the
declared finite search space. A replayed result does not validate the model,
assumptions, data, interpretation or external-world correspondence.

## Scope and limitations

- Execution is restricted to `imia.workflow.run_problem` through the existing
  `imia.experiment` record/replay API: bounded integer variables and declared
  linear constraints.
- This does not execute arbitrary Python, invoke external services, run
  stochastic simulations, conduct laboratory or physical experiments, or
  dynamically choose arbitrary tools.
- Environment and software metadata are caller declarations, not runtime
  attestations. Digests support integrity checks relative to retained values;
  they do not authenticate authors or prevent coordinated rewriting.
- Follow-up tasks are explicitly supplied by the caller. Negative, failed and
  inconclusive outcomes remain available for further investigation.
- Resource cost is the scheduler's declared numeric budget unit, not a measured
  CPU-time or monetary cost unless a caller defines and enforces that mapping.
