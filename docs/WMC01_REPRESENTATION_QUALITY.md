# WMC-01: Representation quality and held-out state prediction

## Objective

Test whether a model's declared representation/prediction preserves numeric
state features required by a task. WMC-01 compares it with two explicit
baselines: persistence (predict the observed state remains unchanged) and a
caller-supplied shuffled/null predictor.

## Evaluator

The imia.representation_quality.evaluate_representation_trial function
evaluates one held-out trial. Required fields include model identity/version,
integer seed, split (validation, test, or ood), predicted state, observed
state, and both baseline predictions. Feature names must match exactly across
all four maps. Optional tolerances and positive feature weights are applied
consistently.

Reported metrics:
- model, persistence, and shuffled mean absolute error;
- weighted model MAE;
- skill relative to each baseline, 1 - MAE_model / MAE_baseline;
- declared required-feature coverage;
- complete per-feature errors and tolerance results for each predictor.

A zero-error baseline makes its skill denominator zero; the skill value is
reported as null rather than infinity or an invented score.

The aggregate_representation_trials function preserves all trial records and
reports mean and population standard deviation across submitted trials. The
caller should submit one evaluation per independently initialized seed. The
function reports distinct seed count but does not assert statistical
independence, calculate confidence intervals, or perform significance tests.

## Protocol requirements

1. Freeze dataset identity, provenance, units, feature semantics, and train /
   validation / test / OOD partitions before model comparison.
2. Never tune model or baseline parameters against test or OOD outcomes.
3. Define the required feature set and weights before evaluation.
4. Include at least five independently initialized seeds for a serious
   comparison; retain every run, failure, and exclusion.
5. Report test and OOD results separately. Do not pool them into one score.
6. Record checkpoint, dataset, code, and protocol digests in the ResearchOS
   evidence dossier, alongside environment and baseline construction.

## Interpretation boundary

Positive skill means lower numeric prediction error than the named baseline on
the supplied held-out records. It does not establish that latent variables are
semantically meaningful, complete, causally identified, physically grounded,
or sufficient for planning. A successful unit test is software evidence only;
benchmark validity requires frozen data, meaningful features, appropriate
baselines, multiple seeds, and independent review.
