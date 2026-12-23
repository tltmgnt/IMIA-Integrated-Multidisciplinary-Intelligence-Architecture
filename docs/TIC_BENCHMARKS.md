# TIC benchmark plan

The initial tests are deterministic reference tests, not evidence of scientific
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
persistence implementation is a reference algorithm, not yet benchmarked for
large complexes. Scores and weights remain provisional until benchmark
calibration and independent review.
