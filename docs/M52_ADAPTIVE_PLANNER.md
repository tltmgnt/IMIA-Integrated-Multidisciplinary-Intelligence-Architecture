# M52 — Adaptive hypothesis and method planning

This prototype proposes alternative research tasks from explicitly supplied gaps. It is a deterministic catalog, not a mathematical reasoning engine. Each gap carries a problem identifier, statement, and evidence reference. Scope, counterexample and reproduction gaps map to different methods. Previously attempted methods can be excluded. The caller supplies the authorized method set before scheduling.

Proposals require review. The scheduler receives a candidate, not an executed experiment or proof. The original proposal and provenance must be retained by the caller: the M51 candidate does not preserve the full proposal. Evidence references and authorization are caller supplied and not independently authenticated. Costs are placeholder units, not resource limits. No automatic discovery, proof verification, or resource expansion is implemented.

Run from repository root with project installed or src on PYTHONPATH:
`python -m unittest discover -s tests -p 'test_m52_adaptive_planner.py'`

Next: persist proposal provenance and attempt history; integrate actual counterexample results, resource authorization and independent review. Never promote a generated hypothesis to a theorem on the basis of scheduling.
