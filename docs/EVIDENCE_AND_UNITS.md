# Evidence Provenance and Physical Quantities (v0.2 foundation)

## Evidence record

The initial `EvidenceRecord` captures a stable evidence identifier, source identifier, exact locator, evidence type, ISO-8601 collection timestamp, acquisition method, source version, license, transformation history, reviewer, and metadata.

The record's SHA-256 digest fingerprints the serialized record. It does not authenticate the publisher, prove that the source is genuine, or show that the evidence supports a claim. Production deployments should add signed provenance, trusted identity, immutable run manifests, and access controls.

## Quantities

The starter unit registry supports selected SI base and derived units. Conversion is allowed only when dimensional vectors match. Temperature conversion currently covers Kelvin only; offset units such as Celsius and Fahrenheit are deliberately excluded until affine conversions are implemented and tested.

This registry is intentionally small. Domain adapters must declare supported units and reject unsupported or ambiguous values rather than silently guessing.


## Point-cloud uncertainty contract

`imia.point-cloud-uncertainty.v1` records the ordered point-cloud shape and coordinate unit, optional per-point/per-coordinate deterministic absolute-error bounds, calibration state and reference, instrument/localization metadata, sampling design and explicit sampling scheme, missingness, dependence, noise-model declaration, and provenance references.

Unknown values are explicit. Missing coordinate bounds remain `null`; they are never replaced with zero. The contract distinguishes `unknown`, `partial`, and `characterized` declaration coverage. “Characterized” means the declared dimensions are populated, not that the measurement process is validated.

Coordinate bounds are worst-case absolute bounds in the declared coordinate unit. They are not standard errors, covariance matrices, probability distributions, or confidence intervals. Sampling and noise declarations are metadata at this stage; no inferential propagation is implied. See `src/imia/point_cloud_uncertainty.py` and `tests/test_point_cloud_uncertainty.py`.


## Deterministic uncertainty propagation to TIC distances

`imia.tic_uncertainty` propagates point-wise coordinate absolute-error bounds to Euclidean pairwise-distance intervals using the reverse and forward triangle inequalities. For observed distance `d_hat`, and Euclidean error radii `r_i` and `r_j` (the L2 norms of each point's coordinate-wise bound vector), the interval is:

`[max(0, d_hat - r_i - r_j), d_hat + r_i + r_j]`.

Vietoris–Rips edge filtration values inherit these intervals. At a supplied threshold, an edge is **definitely present** when its upper bound is at or below the threshold, **possibly present** when its lower bound is at or below the threshold but its upper bound is above it, and **absent** when its lower bound is above the threshold.

These are deterministic worst-case statements conditional on the coordinate bounds being valid. They are not confidence intervals, probability statements, or persistence-diagram bounds. Unknown coordinate bounds produce unknown edge results; they are never replaced by zero. The helper does not yet change the existing TIC persistence computation. See `src/imia/tic_uncertainty.py` and `tests/test_tic_uncertainty.py`.


## Deterministic persistence-diagram stability bound

For a full, untruncated Euclidean Vietoris–Rips filtration on the same indexed vertices, let each point's coordinate-wise absolute-error vector have L2 norm `r_i`. If every true point lies within its declared coordinate bounds, the identity correspondence gives a Gromov–Hausdorff bound of `epsilon = max_i r_i`. Vietoris–Rips stability therefore bounds the bottleneck distance between observed and true persistence diagrams (in each homological dimension, with the same coefficient field) by `2 * epsilon`. Equivalently, every pairwise distance changes by at most `2 * epsilon`, and Rips simplex filtration values are maxima of pairwise distances.

`vietoris_rips_persistence_stability_bound` returns this conservative deterministic bound. It requires known coordinate bounds and a full filtration; it rejects a finite edge cutoff because truncation can censor deaths and create artificial essential classes. The result assumes unchanged vertex correspondence, metric and coefficient field. It is not a statistical confidence interval, and it does not validate the measurement bounds. Unknown bounds remain unknown. See `tests/test_tic_uncertainty.py`.


## Reproducible sampling bootstrap for Rips persistence

The point-cloud uncertainty contract now has an explicit `sampling_scheme` field. The initial bootstrap implementation supports only a declared probability sample with `simple_random_with_replacement`, independent observations, and no missingness. It resamples whole point rows (not individual coordinates), preserving the within-point coordinate vector.

`bootstrap_vietoris_rips_persistence` records the seed, replicate count, original-to-resample row indices, reference persistence diagram, and per-replicate bottleneck distances. Each diagram uses the full observed Euclidean edge range and a caller-selected Rips simplex-dimension cap. Homology dimensions below the cap are reported; the top computed dimension is excluded because its death information would require one more simplex dimension.

The reported q2.5, median and q97.5 are descriptive empirical quantiles of finite bootstrap bottleneck distances only. They are not confidence intervals and have no claimed coverage. Infinite comparisons are counted separately. The method does not account for coordinate measurement-error bounds, finite-population corrections, stratification, clusters, temporal/spatial dependence, missing-data mechanisms or population-level topology. It requires the original ordered point cloud to replay retained row indices. See `src/imia/tic_uncertainty.py` and `tests/test_tic_uncertainty.py`.


## Sampling uncertainty reporting gate

Bootstrap output includes the versioned `imia.sampling-uncertainty-report.v1` reporting contract. It separates finite-replicate empirical summaries from inferential claims, reports finite and infinite replicate counts, and sets `inferential_status` to `not_established`, `confidence_interval` to `null`, and `coverage_evidence` to `null`. Empirical quantiles remain descriptive resampling summaries; they must not be relabelled as confidence intervals. This release deliberately has no path that emits a confidence interval. W2.6 must first evaluate known-truth coverage and calibration under declared sampling regimes before an inferential procedure can be considered.


## Known-truth bootstrap coverage diagnostics

`imia.tic_bootstrap_validation.evaluate_iid_bootstrap_coverage` evaluates the iid Rips bootstrap against explicit finite synthetic populations. For each scenario and sample size it repeatedly draws rows with replacement, computes the exact full-edge-range population diagram, obtains the sample's bootstrap bottleneck-distance distribution, and checks whether the empirical radius at the declared nominal quantile contains the sample-to-population diagram distance.

The output reports empirical coverage, trial-level outcomes, non-finite bootstrap-radius counts, and a Wilson 95% interval for Monte Carlo uncertainty in the observed coverage proportion. That Wilson interval concerns the simulation's coverage rate only; it is not a persistence-diagram confidence interval. Trials with any infinite bootstrap replicate distance have no finite radius and count as uncovered. The report explicitly sets both `scientific_truth_established` and `real_world_calibration_established` to false.

Run the reproducible benchmark from the repository root:

```bash
python benchmarks/evaluate_tic_bootstrap_coverage.py --trials 10 --replicates 50 --sample-sizes 6 9 --output artifacts/tic-bootstrap-coverage.json
```

The included finite populations are a regular 12-point circle, two compact six-point clusters, and a 4-by-3 grid. Results are conditional on these finite populations, the iid with-replacement design, sample sizes, filtration cap and bootstrap settings. They do not establish coverage for continuous distributions, dependent/spatial samples, measurement error, or real scientific data. No confidence interval is enabled by this evaluator. See `src/imia/tic_bootstrap_validation.py`, `benchmarks/evaluate_tic_bootstrap_coverage.py` and `tests/test_tic_bootstrap_validation.py`.
