# Evidence-governed adaptive policy gate v1

Schema: `imia.adaptive-policy-gate.v1`

## Purpose

W3.15 evaluates whether a proposed policy change has enough paired,
predeclared benchmark evidence to be submitted for independent review. It
compares candidate and baseline Brier scores on the same TRAIN and HOLDOUT
case IDs. Lower Brier score is better.

## Gate

A proposal is eligible for review only when:
- baseline and candidate observations are paired on TRAIN and HOLDOUT case IDs;
- TRAIN and HOLDOUT case-ID sets are disjoint (a case cannot leak across partitions);
- the declared minimum TRAIN and HOLDOUT sample counts are met; and
- candidate mean HOLDOUT Brier score improves over baseline by at least the
  declared minimum improvement.

The evaluator does not select thresholds, create benchmark labels, or generate
probability forecasts. It consumes explicit observations from the W3.14
evaluation process. A policy comparison must use the same benchmark cases and
scoring definition for both policies.

## Governance boundary

A passing gate returns `ELIGIBLE_FOR_INDEPENDENT_REVIEW`, not approval.
It does not activate, update, deploy, or learn a policy. It does not prove
causality, calibration, generalization beyond the benchmark, or scientific
truth. A production policy change still requires independent review, documented
benchmark provenance, leakage checks, and an explicit authorized deployment
action.

## Limitations

- Brier score is only meaningful when both policies produce valid forecasts
  for the same outcome space and cases.
- The caller supplies observations and thresholds; this module does not verify
  their provenance or prevent upstream benchmark contamination.
- No confidence interval or statistical significance test is inferred.
- TRAIN/HOLDOUT labels are caller-declared; independent split integrity remains
  an external governance responsibility.

## Split-integrity correction

The evaluator now blocks any case ID present in both TRAIN and HOLDOUT, even
when baseline and candidate observations are paired in both partitions. It
reports the overlap count and the explicit reason
`TRAIN_HOLDOUT_CASE_OVERLAP`. Training and holdout mean Brier scores and
improvements are reported separately; only the predeclared HOLDOUT improvement
threshold determines the improvement criterion. Input elements that are not
`PolicyBenchmarkObservation` instances are rejected with a clear
`ValueError`.

This check prevents a simple identifier-level split overlap. It does not prove
that distinct IDs represent independent underlying observations or that
upstream data, labels, model selection, preprocessing, or repeated subjects
are free of leakage. Those properties still require provenance and benchmark
governance.
