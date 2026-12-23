# W2.6 extended known-truth coverage protocol

**Protocol status:** predeclared diagnostic for the follow-up to PR #432; fixed before inspecting the extended run output.  
**Date:** 2026-12-23.

## Question

Does the current iid-with-replacement bootstrap empirical 95th-percentile bottleneck-distance radius contain the discrepancy between a sampled point cloud's persistence diagram and the exact persistence diagram of its finite synthetic sampling population?

## Fixed design

- Populations: `regular_circle_12`, `two_compact_clusters_12`, and `rectangular_grid_12` as defined by `synthetic_population_scenarios()`.
- Sample sizes: 6 and 9.
- Monte Carlo trials per population/sample-size cell: 50.
- Bootstrap replicates per trial: 100.
- Master seed: 2026122302.
- Sampling: iid simple random sampling with replacement from each fixed 12-point population.
- Topology: Euclidean Vietoris–Rips, GF(2), maximum simplex dimension 2, complete observed edge range.
- Radius: linear-interpolated empirical 95th percentile of bootstrap bottleneck distances from bootstrap resamples to the observed sample diagram.
- Coverage event: the sample-to-exact-population bottleneck distance is no larger than that radius. Any trial with an infinite bootstrap distance or unavailable radius is counted uncovered.
- Reporting: all trial-level outcomes, cell-level empirical coverage, and Wilson 95% intervals for Monte Carlo uncertainty in each coverage proportion.

## Interpretation rules fixed in advance

1. This is a finite-population synthetic diagnostic only. It does not establish coverage for continuous populations or scientific datasets.
2. Wilson intervals quantify Monte Carlo uncertainty in the observed coverage rate; they are not persistence-diagram confidence intervals.
3. No parameter will be tuned on these same six cells and then described as independently calibrated.
4. The 95% target is considered *not demonstrated* unless the evidence is replicated on additional held-out geometries and independent measurement-reference datasets. This run alone cannot pass the W2.6 calibration gate.
5. Report every cell and every uncovered/unavailable-radius trial; do not drop failures.

## Diagnostic hypothesis

The ordinary nonparametric bootstrap approximates sampling variability by resampling from the empirical sample. For small point clouds, repeated rows/duplicate locations and omitted parts of the finite population can change Rips topology. The bootstrap distribution of distance from a resample to the observed sample need not be a calibrated upper bound for distance from the observed sample to the finite-population truth. This is a methodological hypothesis to investigate, not a conclusion established by this protocol.

## Reproduction

```bash
python benchmarks/evaluate_tic_bootstrap_coverage.py \
  --trials 50 --replicates 100 --sample-sizes 6 9 \
  --seed 2026122302 \
  --output tic-bootstrap-extended-coverage.json
```
