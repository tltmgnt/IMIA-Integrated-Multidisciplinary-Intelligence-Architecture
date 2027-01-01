# TGA-Ω M2.5 — Bounded static dry-run evidence

## Purpose

M2.5 adds a deterministic, non-executing estimate of a proposed plan's
operation dependency order and declared resource requirements. It creates a
digest-bound report for review; it does not launch operations, call handlers,
create subprocesses, contact external systems, or measure actual runtime use.

## Interface

`src/imia/tga_dry_run.py` provides:

- `simulate_transformation_plan(plan, operations, simulator_id, simulator_version)`
  validates the M2.2 plan, checks an explicit operation DAG, computes
  deterministic prerequisite-first order, totals caller-declared estimates,
  compares them with the plan's resource budget, and emits a digest-bound
  report.
- `validate_dry_run_evidence(evidence, plan=...)` recomputes the operation DAG,
  estimates, budget comparison, and result status, then verifies the report
  digest and exact plan/source/target binding. A caller cannot make a forged
  estimate valid merely by recomputing the outer digest. It still does not
  establish who produced the report or whether the estimates are accurate.

Each operation has a unique ID, dependency IDs, estimated time, operation
count, and memory requirement. Missing dependencies and cycles block the
simulation. Estimates must be positive integers; unknown fields are rejected
so a command or executable payload cannot be smuggled into this contract.

## Resource accounting

- Time: sum of operation time estimates.
- Operation count: sum of declared operation counts.
- Memory: sum of operation memory estimates as a conservative aggregate.

The memory total is not a measured peak and may overestimate sequential
execution. All estimates are caller-declared; the simulator does not observe
actual execution or resource consumption. A within-budget result therefore
means only that the supplied estimates fit the declared plan budget.

## Statuses

- `STATIC_ESTIMATE_WITHIN_DECLARED_BUDGET`: operation DAG is valid and
  declared estimates fit all plan limits.
- `BUDGET_EXCEEDED`: one or more declared estimates exceed a plan limit.
- `BLOCKED`: operation dependencies are missing or cyclic.

Malformed plans or operation contracts raise `ValueError` before a report is
issued.

## Assurance and authority boundaries

Every report binds the plan ID/digest, source/target state digests, simulator
identity/version, normalized operation inputs, resource estimates, and result.
The report's SHA-256 digest detects payload changes; it is not a signature,
trusted timestamp, execution attestation, or proof of estimate accuracy.

The report always retains:
- `execution_observed: false`
- `actual_resource_usage: NOT_MEASURED`
- `prerequisite_completion: NOT_ASSESSED`
- `evidence_authenticity: UNVERIFIED`
- `evidence_truth: UNVERIFIED`
- `independent_verification: NOT_PERFORMED`
- `execution: NOT_AUTHORIZED`
- `authorization: NOT_REQUESTED`
- `gap_closure: NOT_AUTHORIZED`

This static estimator is not an operating-system sandbox or runtime resource
enforcer. Actual execution, if ever authorized in a later milestone, requires
separate isolated execution controls and independent verification.

## Tests

`tests/test_tga_dry_run.py` covers deterministic ordering, resource-budget
overruns, missing dependencies, cycles, duplicate IDs, malformed estimates,
unknown fields, empty inputs, exact-plan binding, tampering, and authority
boundaries.
