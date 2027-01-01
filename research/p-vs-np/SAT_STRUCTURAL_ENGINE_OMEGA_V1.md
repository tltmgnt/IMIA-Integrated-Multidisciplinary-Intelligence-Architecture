# SAT Structural Engine Ω — first executable increment

**Status:** implemented as an exploratory descriptor; no new complexity result is claimed.

## Purpose

Provide a deterministic, dependency-free baseline extractor for DIMACS CNF. It creates a normalized formula view, audits the normalization, and emits coarse descriptors of the incidence and primal graphs. The output is intended for comparative experiments and counterexample generation, not as a proposed new complexity invariant.

## Run

```bash
python -m imia.p_vs_np_sat_structure path/to/instance.cnf
```

The JSON result includes a schema version, normalization counts, clause-width histogram, incidence/primal graph sizes, component counts, degree histograms, incidence cycle rank, polarity profile, and a SHA-256 fingerprint of the feature vector.

## Mathematical contract

- The declared variable universe is retained, including isolated variables.
- DIMACS clauses may span lines; each clause must terminate with zero.
- Empty clauses are retained (and represent contradiction); an empty conjunction is retained.
- Duplicate literals and duplicate clauses are removed; tautological clauses are dropped. These transformations preserve satisfiability.
- Variable renaming and clause permutation preserve the emitted feature vector.
- The feature vector is lossy. Distinct and non-isomorphic formulas can collide.
- It is not invariant under arbitrary polynomial-time reductions and is not a complete graph-isomorphism invariant.
- It does not compute treewidth, pathwidth, h-modularity, SAT answers, proof lengths, or circuit complexity.

## Next research gates

1. Compare this baseline against exact/ certified primal, dual, and incidence width measures and literature-known parameters.
2. Add explicit formula families and adversarial collision pairs.
3. Test feature stability under selected standard reductions and record distortion, rather than assuming invariance.
4. Measure extraction cost and decomposition-construction cost separately.
5. Promote no candidate to a theorem without a precise implication, proof, adversarial review, and independent reproduction.

A finite benchmark result can falsify a proposed descriptor claim; it cannot establish P = NP or P != NP.
