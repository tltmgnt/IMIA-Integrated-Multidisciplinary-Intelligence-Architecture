# M44 — Proof Strategy Execution and Root Closure

The execution adapter traverses the M43 dependency graph in prerequisite-first order and calls the M42 reviewed Lean search for reachable goals. Each job supplies an exact proposition, candidate identity, theorem name and reviewed specifications. A global attempt budget bounds the search. Missing, rejected or failed prerequisites block dependent jobs. Results and a digest preserve execution lineage.

## Limits

This is orchestration, not autonomous lemma synthesis. The caller supplies the root composition and reviewed manifests. A root search accepted by Lean is not proof that it used the supplied lemmas: semantic composition and statement correspondence require review. No independent reproduction, claim promotion, or Millennium Problem solution is established. Lean runs in the existing unsandboxed environment; use trusted inputs and controlled projects. The adapter records returned search evidence but does not independently authenticate it. Tests use mocked search, not a real Lean toolchain.

## Tests

Eight test functions cover dependency order, missing prerequisites, budget exhaustion, mismatched propositions, rejection, cycles, execution errors and invalid budgets. Execution and CI must be confirmed separately.
