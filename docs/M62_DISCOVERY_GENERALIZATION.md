# M62 — Scientific Discovery Generalization Engine Ω

## Purpose

M62 adds a governed test between reproducing a result and claiming that a
hypothesis generalizes. It compares caller-supplied predictions with observations
in explicitly held-out domains, stratifies errors by condition, identifies
observed failure regions, and preserves negative results and provenance.

## Interface

`Observation(dataset_id, domain, condition, predicted, observed, provenance_id)`

`DiscoveryGeneralizationEngine(path).assess(hypothesis_id, observations,
holdout_domains, absolute_error_tolerance=..., minimum_training_records=2,
minimum_holdout_records=2)`

The engine persists the complete input observations, thresholds, assessment,
and provenance identifiers in SQLite. `history(hypothesis_id=None)` retrieves
the stored records in insertion order.

## Decision states

- **PASS** — minimum record counts are met and every supplied holdout absolute
  error is within the declared tolerance.
- **FAIL** — at least one supplied holdout observation exceeds the tolerance.
- **INCONCLUSIVE** — the configured minimum training or holdout count is unmet.

A discrepancy candidate is a condition-stratified description of observed
prediction error. It is a prompt for investigation, not an asserted cause,
causal explanation, or new scientific law.

## Assurance boundaries

- Holdout domains are explicitly supplied by the caller; the engine does not
  certify that the split is unbiased or that records are independent.
- Predictions, observations, measurement scales, tolerances, and provenance
  identifiers are caller-supplied.
- A PASS is limited to the supplied holdout observations. It is not proof,
  causal identification, independent reproduction, or universal generalization.
- The engine does not execute model code, promote claims, or mutate M57/M58
  lifecycle state.
- SQLite persistence is an evidence record, not tamper-proof storage.

## Validation

Regression tests cover pass/fail/inconclusive outcomes, holdout requirements,
non-finite values, discrepancy stratification, provenance retention, and
append-only history. Test execution and CI status must be confirmed separately
before describing the milestone as validated.
