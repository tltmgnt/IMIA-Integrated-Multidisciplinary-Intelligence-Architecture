# M64 — Evidence-Guided Hypothesis Evolution Ω

## Purpose

M64 compares multiple researcher-supplied hypotheses against recorded observations,
preserves version ancestry, identifies contradicted and underdetermined candidates,
and recommends unobserved experiments where candidate predictions disagree.

## Core records

- `Hypothesis`: stable ID, statement, experiment-to-prediction mapping, optional
  parent hypothesis ID, and provenance IDs.
- `Evidence`: experiment ID, observed value, and provenance ID.
- `HypothesisAssessment`: evidence count, mean absolute error, residuals, and
  status (`CONSISTENT_WITH_EVIDENCE`, `CONTRADICTED_BY_EVIDENCE`, or
  `UNDERDETERMINED`).

## Workflow

1. Supply at least two competing hypotheses and their quantitative predictions.
2. Supply observations linked to experiment and provenance identifiers.
3. Compare predictions with observations under an explicit error tolerance and
   minimum evidence count.
4. Rank candidates with sufficient evidence by mean absolute error.
5. Recommend unobserved experiments with the greatest prediction spread.
6. Persist the complete comparison and hypothesis version records.

## Important interpretation

A candidate marked `CONSISTENT_WITH_EVIDENCE` is not accepted as true. It only
fits the supplied observations within the declared tolerance. A contradicted
candidate remains in the record as a negative result. A discriminating experiment
is a recommendation based on prediction spread, not a validated information-gain,
feasibility, or utility calculation.

## Assurance boundaries

All hypothesis statements, predictions, observations, measurement scales,
thresholds, and provenance identifiers are caller-supplied. The engine does not
generate causal explanations, execute experiments, authenticate sources, or
change M57/M58 claim lifecycle states. SQLite persistence is not tamper-proof.
Independent review and actual experiment execution remain separate requirements.

## Validation

Ten regression tests cover ranking, disagreement-based experiment selection,
underdetermined and contradicted hypotheses, ties, lineage/history persistence,
duplicate IDs, non-finite values, and negative evidence retention. Test and CI
execution must be confirmed separately.
