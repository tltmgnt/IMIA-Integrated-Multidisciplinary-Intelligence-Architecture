# W2.7 held-out evaluation of alternative topological uncertainty radii

**Status:** predeclared comparison protocol; no alternative is endorsed or calibrated by this document.  
**Date:** 2026-12-23.  
**Motivation:** W2.6 extended diagnostics found empirical nominal-95% coverage of 48% and 54% for the 12-point circle, 92% for both cluster sample sizes, and 88%/90% for the grid.

## Objective

Determine whether candidate uncertainty-radius procedures improve known-truth coverage on geometries that are not used to choose their settings. The target remains the bottleneck distance from the sampled cloud's persistence diagram to the exact finite-population diagram.

## Data separation

- **Development-only diagnostics:** the three W2.6 populations (12-point circle, two compact clusters, 4×3 grid). These may be used to debug implementation and understand failure modes, but not to select a final method and claim held-out performance.
- **Held-out finite populations:** (1) a 16-point ellipse with unequal axes; (2) a 4×4 square grid; (3) two separated 8-point clusters; (4) a 16-point crescent-like arc population. Exact coordinates and scenario identifiers must be committed before candidate results are inspected.
- **Sample sizes:** 8 and 12 from each 16-point finite population.
- **Monte Carlo trials:** at least 200 per held-out scenario/sample-size cell.
- **Resampling replicates:** at least 500 per trial for stochastic candidates; deterministic candidates retain their exact output.
- **Seeds:** fixed master seed 2026122307; derive and retain independent per-trial seeds.

## Candidate procedures to compare

1. **Baseline iid bootstrap:** existing resample-with-replacement distance distribution and empirical 95th-percentile radius.
2. **m-out-of-n subsampling:** draw subsets without replacement from the observed sample, using fixed m=floor(0.8n); compute subset-to-observed bottleneck distances and the empirical 95th-percentile radius. No scaling factor is assumed unless separately justified and preregistered.
3. **Delete-one jackknife diagnostic:** compute each leave-one-out diagram's bottleneck distance to the observed diagram and report the maximum and empirical 95th-percentile distances as descriptive radii. This is a diagnostic comparator, not presumed to have a coverage interpretation.

All methods use the same metric, coefficient field, simplex cap, filtration convention, sample draws and finite-population truth diagrams. If a candidate produces a non-finite or unavailable radius, its trial is uncovered. Do not omit failures.

## Reporting

For every method and held-out cell, retain trial-level sampled indices, method seed, all resampling distances or sufficient raw values to reconstruct the radius, radius, sample-to-population discrepancy, coverage indicator and non-finite count. Report empirical coverage, Wilson 95% Monte Carlo intervals, radius distributions and failure counts. Intervals quantify Monte Carlo uncertainty in coverage proportions only.

## Decision rules

- Do not tune on held-out outcomes.
- Do not call any candidate a 95% confidence procedure based only on these finite synthetic tests.
- A candidate may be described as *better-performing on this held-out synthetic suite* only if its full cell-level results and failures are reported; do not hide scenario-specific undercoverage behind an aggregate.
- A method that improves one geometry but materially undercovers another is not generally calibrated.
- Real scientific calibration still requires independent measurement-reference datasets, explicit sampling-design assumptions and measurement-error handling.

## Reproduction and audit

The implementation must expose a deterministic CLI, version its report schema, retain raw trial-level outcomes, test reproducibility and fail closed for unsupported designs. The report must link this protocol and the W2.6 results. No confidence interval for persistence diagrams may be added as part of this work without separate mathematical justification and validation.
