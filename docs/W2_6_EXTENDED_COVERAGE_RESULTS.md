# W2.6 extended known-truth coverage results

**Status:** completed synthetic diagnostic; calibration not established.  
**Protocol:** [W2.6 extended coverage protocol](W2_6_EXTENDED_COVERAGE_PROTOCOL.md).  
**CI run:** [51425409384](https://github.com/tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture/actions/runs/51425409384).  
**Artifact:** `tic-bootstrap-extended-coverage`, ID `17702165980`, retained until 2027-03-23.

## Fixed design

- Three deterministic finite populations: 12-point regular circle, two compact clusters, and 4×3 grid.
- Sample sizes 6 and 9; 50 Monte Carlo trials per cell.
- 100 iid bootstrap replicates per trial.
- Master seed `2026122302`; nominal empirical bootstrap-radius quantile 95%.
- Coverage means the sample-to-exact-finite-population bottleneck distance is no larger than the empirical bootstrap radius.
- Any trial with an infinite bootstrap replicate distance or unavailable radius counts as uncovered.

## Results

| Finite population | Sample size | Covered / trials | Empirical coverage | Wilson 95% Monte Carlo interval | Unavailable radii |
|---|---:|---:|---:|---:|---:|
| Circle | 6 | 24 / 50 | 48% | 34.8%–61.5% | 2 |
| Circle | 9 | 27 / 50 | 54% | 40.4%–67.0% | 0 |
| Two compact clusters | 6 | 46 / 50 | 92% | 81.2%–96.8% | 0 |
| Two compact clusters | 9 | 46 / 50 | 92% | 81.2%–96.8% | 0 |
| Rectangular grid | 6 | 44 / 50 | 88% | 76.2%–94.4% | 0 |
| Rectangular grid | 9 | 45 / 50 | 90% | 78.6%–95.7% | 0 |

The JSON retains every trial outcome, including bootstrap radius, sample-to-population distance, replicate seed, sampled row indices, coverage indicator and infinite-replicate count.

## Interpretation

The circle undercoverage persists and is substantial in this diagnostic: empirical coverage is 48% for sample size 6 and 54% for sample size 9, against a nominal 95% radius. The other two geometries are closer to nominal but still below 95% in point estimate. The Wilson intervals describe Monte Carlo uncertainty in each coverage proportion; they are not persistence-diagram confidence intervals.

The two unavailable circle radii at sample size 6 were counted as uncovered. No unavailable radii occurred in the other five cells. This is deliberately conservative and avoids silently conditioning coverage on finite bootstrap output.

This is evidence against treating the current resample-to-observed empirical radius as a generally calibrated 95% confidence radius, at least for the tested small finite circle population. It is not a theorem about all point clouds. These are finite synthetic populations and a specific sampling/filtration setup; no continuous-population, real-data or scientific calibration claim follows.

## Methodological diagnosis to test next

A likely failure mode is a mismatch between the bootstrap target and the coverage target. Bootstrap distances measure resample-to-observed discrepancy, while the coverage event measures observed-to-finite-population discrepancy. Resampling cannot introduce population locations absent from the observed sample, and repeated row indices create duplicate points. On a small circle, omitted arcs may materially alter the topology of the observed cloud while remaining underrepresented in its empirical bootstrap distribution. This is a plausible explanation, not established causality.

## Validation

On CI run 51425409384, all jobs passed:
- Ruff and main test job (including the extended 50×100 diagnostic and artifact upload).
- Independent GUDHI reference comparison.
- Annotation-governance checks.
- Lean formal build.

The extended JSON artifact is retained for 90 days. Reproduce with:

```bash
python benchmarks/evaluate_tic_bootstrap_coverage.py \
  --trials 50 --replicates 100 --sample-sizes 6 9 \
  --seed 2026122302 \
  --output tic-bootstrap-extended-coverage.json
```

## W2.6 disposition

The evaluator and predeclared extended diagnostic are implemented and validated. **The calibration objective remains open.** Do not label the empirical radius a confidence interval or claim 95% coverage. Next work should compare candidate alternatives on held-out geometries (not these tuning scenarios), retain every failure, and seek independent measurement-reference datasets before any scientific calibration claim.
