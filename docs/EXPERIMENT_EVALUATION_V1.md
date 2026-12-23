# Experiment evaluation and learning evidence v1

Schema: `imia.experiment-evaluation.v1`

## Purpose

W3.14 compares W3.12's retained computational experiment outcome with an
optional, explicit categorical forecast. It preserves scored and unscored
evaluations, reports forecast error, and can measure entropy change when
comparable prior and posterior distributions over the same declared outcome
space are supplied.

## Forecast scoring

A forecast must explicitly assign probabilities to all five W3.12 outcome
classes and sum to one:

- `REPRODUCED_FEASIBLE_CANDIDATE`
- `REPRODUCED_NO_FEASIBLE_CANDIDATE`
- `EXECUTION_FAILED`
- `REPLAY_INVALID`
- `REPLAY_DIVERGED`

The evaluator reports the multiclass Brier score (lower is better) and
surprisal in bits for the observed outcome. If the observed outcome was
assigned probability zero, surprisal is undefined/infinite and is represented
as null with an explicit zero-probability flag. Missing forecasts are retained
as `NOT_EVALUABLE`, not silently discarded.

W3.13's weighted candidate-ranking score is a heuristic and is never treated
as a probability forecast.

## Uncertainty change

Optional prior and posterior distributions must cover exactly the same
five-outcome space and each sum to one. Entropy is measured in bits; reported
reduction is prior entropy minus posterior entropy. Negative values are
preserved and mean uncertainty increased under the supplied distributions.
These values are only as meaningful as the caller's probability model and
measurement process; the module does not infer distributions from outcomes.

## Learning and governance boundary

The summary aggregates observed scoring metrics but does not train or update a
ranking policy. No minimum sample size, calibration claim, causal attribution,
or ranking improvement is asserted. A future policy update requires a
predeclared benchmark, held-out evaluation, enough independently labelled
outcomes, and review. Failed execution and replay outcomes remain first-class
observations. No finding, claim, hypothesis, or knowledge state is promoted.

## Limitations

- Evaluates the bounded computational outcomes returned by W3.12 only.
- Forecast probabilities and uncertainty distributions are caller declarations.
- Brier score on a small sample is descriptive, not proof of calibration.
- Entropy reduction is not measured unless comparable distributions are
  supplied before and after the experiment.
- Does not establish model validity, scientific truth, or real-world effects.
