# Milestone 38 — Autonomous Scientific Claim Robustness, Sensitivity & Causal Validation Ω

## Scope
This milestone adds three deterministic analysis functions that consume caller-supplied results:
1. Scenario robustness against declared metric contracts.
2. Predicted-versus-observed intervention consistency.
3. Structural comparison of alternative causal graphs.

## Robustness assessment
A claim is bound to a claim ID and source SHA-256. Each baseline metric has a declared contract: STABLE, NON_DECREASING, or NON_INCREASING, with an explicit numeric tolerance. Each stress scenario supplies a complete metric vector and a unique scenario ID. The engine reports absolute and relative changes, per-metric pass/fail, scenario coverage, and failed conditions.

## Intervention consistency
Intervention records bind predicted and observed effects, tolerance, expected direction, design label, and evidence reference. The engine reports prediction error and direction disagreement. It does not validate randomization, identify confounders, estimate causal effects, or infer causality from observational records.

## Causal-structure comparison
Compares supplied directed edge sets and reports shared, added, and removed edges. This is a structural diff, not causal discovery or proof that an edge is causal.

## Governance
All reports are digest-bound and read-only. They do not mutate ProofRegistry, change claim state, revoke evidence, or automatically reject/promote claims. Findings require human review and any TECT-X transition must use the existing Milestone 36 governance gate.

## Trust boundaries and limitations
- Scientific models and stress scenarios are evaluated externally; this package does not execute arbitrary models.
- Robustness applies only to the supplied scenarios, metrics, contracts, and tolerances.
- Results depend on the correctness of caller-provided baseline and scenario outputs.
- Intervention consistency is not causal identification; design labels are asserted, not independently verified.
- Graph comparison identifies structural differences only; observational equivalence and causal validity are not established.
- SHA-256 provides integrity binding, not signer authentication or source truth.

## Tests authored
Eleven tests cover deterministic output, sensitivity detection, scope limitation, contract validation, non-finite values, duplicate scenarios, intervention agreement/disagreement, evidence references, graph diffs, malformed edges, and governance boundaries.
