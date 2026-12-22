# Milestone 160 — End-to-End Millennium Problem Research Evaluation

## Purpose

Run a common, adapter-driven evaluation across the seven registered Millennium
Problem research tracks. Six tracks are open problems; the Poincaré conjecture
is included only as a historical positive control.

## Included

- One consistent eight-stage benchmark pipeline per registered problem adapter.
- Per-problem and aggregate completion/evidence metrics.
- Adapter-reported candidate-generation, proof-obligation, and dependency metrics.
- Separate counts for formal-execution and independent-verification stage passes.
- Optional read-only Milestone 159 acceptance decisions keyed to benchmark case ID.
- Deterministic report digest and tamper validation.
- Explicit separation of the six open problems from the historical control.

## Running

Provide an injected stage runner to `evaluate_millennium_research`. It receives
a `BenchmarkCase` and one canonical stage name and must return the same mapping
contract used by `imia.mathematical_benchmark.run_benchmark`.

Optional evidence counters may be included under `evidence`:
`candidates_generated`, `proof_obligations_total`,
`proof_obligations_covered`, `dependencies_total`, and
`dependencies_resolved`. Counters are reported as adapter-supplied metrics,
not independently verified facts. Formal execution and independent verification
are counted only when the corresponding stage explicitly returns `PASS`.

Optional `acceptance_decisions` maps case IDs to the exact decision vocabulary
from Milestone 159. This parameter records supplied decisions; it does not
create, authenticate, or revalidate Milestone 159 evidence.

## Interpretation and safety

- `COMPLETED_WITH_EVIDENCE` means the configured benchmark stages passed with
  evidence digests. It does not mean the target theorem is proved.
- Candidate throughput and obligation coverage are workflow metrics, not
  mathematical progress claims.
- A Lean execution pass only records the adapter's execution-stage result.
- Independent verification is counted separately and is not inferred from
  formal execution.
- Reviewer, runner, and environment trust remain governed by upstream evidence
  modules and their documented limitations.
- Every report preserves `proof_validity=NOT_VERIFIED`,
  `millennium_problem_resolution=NOT_ASSESSED`, and
  `claim_state_mutated=false`.
- The Poincaré historical positive control is never counted among the six open
  Millennium Problems.

The evaluator does not generate mathematical candidates itself, launch Lean,
authenticate adapters, establish theorem truth, or claim a Millennium Prize
problem has been solved.
