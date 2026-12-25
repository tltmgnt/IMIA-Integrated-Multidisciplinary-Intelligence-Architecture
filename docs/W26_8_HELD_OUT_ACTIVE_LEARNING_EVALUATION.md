# W26.8 — Held-out active-learning evaluation

## Purpose

Evaluate whether active-learning experiment selection produces greater realized uncertainty reduction than named baselines on held-out cases. The evaluator does not train or tune the selector.

## Case contract

Each held-out case contains:
- a unique `case_id` and optional domain `stratum`;
- a normalized prior over mutually exclusive hypotheses;
- candidate experiments using the existing `ExperimentCandidate` likelihood contract;
- an observed outcome for every candidate experiment.

The caller separately supplies training-case IDs and a mapping from baseline names to candidate experiment IDs. Train/test overlap, duplicate IDs, unknown baseline experiments, missing outcomes and outcomes with zero predictive probability fail closed.

## Metrics

For each method and case:
- expected information gain is the selector's model-based expectation before observing the outcome;
- realized information gain is prior entropy minus posterior entropy after the supplied observed outcome;
- prediction error is realized minus expected information gain.

Pointwise realized information gain can be negative. It is not clamped to zero. The evaluator reports method means/ranges, paired per-case deltas against each baseline, positive/tie/negative case fractions and domain-stratified means.

## Evidence boundary

This is a deterministic evaluation harness, not a dataset or completed benchmark. Outcome records, priors and likelihoods are caller-supplied. The module does not authenticate held-out status, prevent leakage outside the supplied ID comparison, execute experiments, validate measurements, estimate causal effects, or establish scientific truth. Statistical confidence intervals, power analysis and independent benchmark curation remain future work.
