# IMIA Milestone 17 — Autonomous Diagnostic Experiment Orchestration Ω

## Purpose

Turn Milestone 16's proposed discriminating tests into controlled, auditable
diagnostic executions. The implementation is a bounded orchestration layer
over the existing `ReproductionEngine`; it does not execute arbitrary shell
commands or claim autonomous scientific discovery.

## Workflow

1. Validate the baseline reproduction manifest.
2. Freeze a finite-JSON diagnostic protocol and compute its canonical digest.
3. Validate each preregistered variant. A variable may occur only once per
   plan, and each variant must declare distinct baseline and test values.
4. Bind the protocol, protocol digest, and single-variable assignment into a
   reproduction manifest.
5. Execute each variant through the deployment-provided reproduction runner.
6. Preserve the run ID, output digest, status, error, and reproduction ledger
   record hash in a diagnostic session.
7. Classify the outcome as `SUPPORTS_EXPECTED_BEHAVIOR`,
   `CONTRADICTS_EXPECTED_BEHAVIOR`, or `INCONCLUSIVE`.
8. Recommend temporal revalidation when evidence is contradictory or
   inconclusive. No claim is automatically invalidated and the temporal
   registry is not directly mutated.

## API

`DiagnosticExperimentOrchestrator(reproduction_engine, path=":memory:")`

`run_plan(baseline_manifest, protocol, variants, runner, executor_id=...)`

Each variant requires `variable`, `baseline_value`, `test_value`, and a
SHA-256 `expected_output_digest`. The runner receives these additional
manifest fields:

- `diagnostic_protocol`
- `diagnostic_protocol_digest`
- `diagnostic_assignment` (including `changed_variable_count: 1`)

Use the reproduction engine's persisted ledger to inspect the referenced
execution records. The diagnostic session ledger is append-only at the SQL
row level and hash-chained; `verify_ledger()` checks its internal chain.

## Evidence and governance boundaries

- A one-variable assignment is a protocol declaration, not proof that all
  other runtime state was held constant.
- Runner isolation, effective-input capture, and execution provenance require
  deployment-level attestation.
- Output matching is only as meaningful as the preregistered expected-output
  digest and its comparison semantics. Stochastic or tolerance-based outputs
  need a separately specified comparison protocol.
- Outcome labels describe agreement with expected behavior; they do not
  establish that the changed variable caused the outcome.
- The diagnostic ledger is tamper-evident, not tamper-proof against a
  privileged database administrator.
- Revalidation is a recommendation. An authorized governance workflow must
  submit the event to the temporal registry.

## Validation

Eight focused unit tests are included. Run them in the repository environment:

```bash
pytest -q tests/test_diagnostic_orchestrator.py
```
