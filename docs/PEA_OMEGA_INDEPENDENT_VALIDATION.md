# PEA-Ω Independent Validation Protocol

## Purpose and scope

This protocol adds an independently implemented Rust reference for selected
PEA-Ω statistics. It is intended to detect implementation defects through
hand-calculated known-truth cases and future cross-language conformance work.
It does not establish psychometric validity, reviewer competence, empirical
improvement, or production readiness.

The Rust implementation is separate from the Python adapter and uses only
the standard library. Python remains the end-user measurement interface;
Rust is an independent calculation oracle.

## Frozen estimands

| Estimator | Definition | Interpretation |
|---|---|---|
| Brier score | Mean squared error of binary probability forecasts | Lower is better on the evaluated sample; not a truth guarantee |
| Equal-width ECE | Sample-weighted absolute difference between mean forecast and observed rate per bin | Depends on bin count and sample composition |
| Wilson 95% interval | Score interval for each bin's observed binary outcome proportion | Not an interval for ECE |
| Fleiss' kappa | Chance-corrected agreement for a fixed number of raters per item | Agreement is not correctness or construct validity |

The Rust reference rejects non-finite or out-of-range probabilities, invalid
bin counts, empty samples, ragged rating matrices, and undefined
chance-agreement denominators.

## Known-truth test vectors

Executable tests include these hand-checkable vectors:

1. Perfect forecasts: (1.0, true) and (0.0, false) produce Brier = 0 and ECE = 0.
2. One-bin calibration: (0.9, true) and (0.8, false) produce Brier = 0.325 and ECE = 0.35.
3. A four-item, three-rater matrix produces observed agreement 5/6,
   expected agreement 37/72, and Fleiss' kappa 23/35.
4. NaN, infinity, probabilities outside [0, 1], empty samples, invalid bins,
   ragged ratings, and single-category agreement matrices are rejected.

These are software conformance vectors, not empirical datasets. Expected
values are independently derived by hand from the estimator definitions.

## Required next validation stages

### Stage A — Cross-language differential conformance

Run identical frozen fixtures through Python and Rust and compare Brier,
ECE, Wilson bounds, and Fleiss' kappa under declared floating-point
tolerances. Any unexplained discrepancy blocks release. This PR adds the
Rust reference and hand-calculated tests; automated Python-to-Rust fixture
interchange remains follow-up work.

### Stage B — Preregistered held-out evaluation

Before collecting outcomes, publish the sampling frame, inclusion/exclusion
rules, outcome adjudication procedure, binning strategy, primary metrics,
uncertainty method, subgroup analyses, and stopping rule. Separate
development/calibration data from held-out evaluation data. Do not tune
thresholds or bins on held-out data.

### Stage C — Reviewer and test-retest study

Use authenticated reviewer identities and a documented rater training
protocol. Measure within-rater test-retest stability and between-rater
agreement on blinded cases. Report missingness, prevalence, category
marginals, confidence intervals, and disagreement cases. Kappa alone is
not a complete reliability assessment.

### Stage D — Distribution shift and adversarial challenge

Predefine shifts in domain, case difficulty, evidence completeness, and
class prevalence. Include malformed, contradictory, duplicated, stale, and
strategically misleading observations. Report performance by stratum and
retain failures; do not silently discard difficult cases.

### Stage E — Governance and reproducibility

Verify source provenance separately from content digests. Preserve immutable
input fixtures, software versions, command lines, seeds, outputs, and
reviewer adjudications. Confirm PEA remains advisory and only TECT-X's
separately authorized governance process can transition claims.

## Assurance boundary

Passing these Rust tests means only that the independent implementation
matches the listed known-truth calculations and rejects listed invalid
inputs. It does not prove Python conformance until cross-language
differential tests run. It does not establish scientific validity or
authorize a TECT-X state transition.
