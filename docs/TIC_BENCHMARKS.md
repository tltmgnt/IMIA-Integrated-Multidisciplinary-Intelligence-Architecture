# TIC benchmark plan

The repository includes a versioned, bounded workload generator, raw-sample benchmark reports, a workload-aware comparison tool, a separate profiler, and a scheduled multi-platform artifact workflow. The initial tests are deterministic reference tests, not evidence of scientific
performance. Before describing TIC as validated, publish a versioned benchmark
set and independently reproduced results.

| Track | Measurement |
|---|---|
| Structural detection | Precision, recall and F1 on injected missing/unexpected structures |
| False-positive control | False discoveries on valid and intentionally enriched models |
| Topological correctness | Betti numbers against hand-checked finite complexes |
| Persistence correctness | Birth/death intervals against hand-reduced filtered-complex fixtures |
| Noise stability | Score and invariant variation under controlled perturbations |
| Evidence traceability | Fraction of gaps with resolvable source identifiers |
| Uncertainty calibration | Calibration error against held-out outcomes |
| Cross-domain mapping | Preservation of declared invariants under reviewed mappings |
| Reproducibility | Independent replay and artifact-digest agreement |
| Proof integrity | Rejection of invalid proof artifacts and statement mismatches |
| Research utility | Ablation-tested improvement in expert gap-triage quality |

## Executable workload suite

Run a bounded local matrix from the repository root:

~~~bash
python benchmarks/benchmark_tic.py \\
  --sizes 6 8 10 12 --dimensions 2 3 \\
  --metrics euclidean manhattan \\
  --threshold-fractions 0.5 1.0 --repeats 7 \\
  --source-revision "$(git rev-parse HEAD)" \\
  --output tic-benchmark.json
~~~

The threshold fraction is relative to the unit-cube diameter for the selected metric: `sqrt(d)` for Euclidean and `d` for Manhattan in dimension `d`. This provides sparse and full-cutoff workloads without changing the point cloud. Every case records point count, coordinate dimension, metric, cutoff fraction and absolute cutoff, simplex and pairwise-distance counts, deterministic seed, stage timings, raw repetitions and traced Python allocation peaks. The comparison tool refuses workload-set drift rather than pairing unlike cases. Legacy v1 reports without explicit metric/cutoff metadata are interpreted as Euclidean/full-diameter workloads.

The scheduled GitHub Actions workflow sweeps both metrics and both cutoff fractions on Linux and Windows and retains raw artifacts for 90 days. These are bounded reference-backend workloads, not large-scale or scientific validation.

## Minimum protocol

1. Version and hash datasets, target specifications and expected defect locations.
2. Separate development and held-out evaluation datasets.
3. Blind defect locations from the evaluated system.
4. Report precision, recall, F1, false-positive rate and confidence intervals.
5. Compare with simple graph-difference and domain-specific baselines.
6. For persistence, compare intervals with independently reduced reference
   matrices and include tied-filtration and essential-class fixtures.
7. Run ablations for each GSI component and weight set.
8. Have an independent reviewer reproduce tables from retained artifacts.
9. Report domain-stratified results; do not hide weak domains in aggregate scores.

## Release gate

This is an engineering increment, not a 10/10 validation result. The
persistence implementation is a reference algorithm. The new workload matrix
covers metric and cutoff variation but remains capped at 32 points and Rips
dimension 2; it is not evidence of large-complex scalability. Scores and weights remain provisional until benchmark
calibration and independent review.
