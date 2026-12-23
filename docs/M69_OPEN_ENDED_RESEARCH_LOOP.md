# M69 — Open-Ended Research Loop Ω

## Purpose

M69 joins the research lifecycle into a persistent iterative control loop:
question generation → hypothesis work → experiment design → execution or
observation → evidence review → next cycle. The cycle can continue while
unresolved, but every run is bounded by explicit resource and iteration limits.

## Execution contract

The caller supplies a runner with signature `runner(stage, context)`. Stages
are invoked in order: `QUESTION`, `HYPOTHESIS`, `EXPERIMENT_DESIGN`,
`EXECUTION`, and `EVIDENCE_REVIEW`. Each result includes JSON-serializable
`result` and a non-negative integer `execution_units`. Evidence review must
also return one of `SUPPORTED_IN_TESTED_CONDITIONS`,
`CONTRADICTED_IN_TESTED_CONDITIONS`, `INCONCLUSIVE`, `UNVERIFIED`, or
`INSUFFICIENT_EVIDENCE`.

The runner is an integration boundary. It may adapt M63–M68, but this milestone
does not silently invoke or claim successful execution of those modules.

## Governance

`LoopPolicy` provides:
- `max_cycles`: maximum completed iterations;
- `max_execution_units`: cumulative declared execution budget;
- `max_stage_calls`: maximum runner invocations;
- `stop_on_runner_error`: stop on adapter failure;
- `stop_on_terminal_evidence`: stop when evidence review returns supported
  or contradicted in tested conditions.

Budgets are checked before and after each stage. A stage is atomic from the
orchestrator's perspective: if a runner reports a cost greater than the
remaining budget, that completed stage is recorded and the campaign stops
after charging the reported cost. These are declared accounting units, not
OS-enforced CPU, memory, network, or wall-clock limits.

## Persistence and audit trail

SQLite persists campaign state, context, cycle count, cumulative execution
units, stage-call count, stop reason, evidence status, and ordered stage
events. Failed stages are recorded. Campaigns that are stopped or paused are
not silently resumed; create a new campaign when changing policy or resuming
work.

## Assurance boundary

The loop coordinates supplied components; it does not itself generate
scientific facts, authenticate evidence, establish causal relationships,
independently reproduce results, prove hypotheses, or promote claims in M57 or
M58. `SUPPORTED_IN_TESTED_CONDITIONS` and
`CONTRADICTED_IN_TESTED_CONDITIONS` are bounded review labels, not universal
truth values. The runner's output and cost declaration remain caller-supplied.
