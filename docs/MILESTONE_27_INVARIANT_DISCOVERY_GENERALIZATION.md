# Milestone 27 — Autonomous Mathematical Invariant Discovery & Conjecture Generalization Ω

## Objective
Discover low-complexity affine equalities shared by observed counterexample witnesses, evaluate them on a separately supplied holdout set, and challenge them using counterexamples found in expanded finite domains.

## Method
1. Normalize integer witness samples with identical variable sets.
2. Enumerate nonzero integer coefficient vectors within a declared coefficient bound; retain exact affine equalities shared by all training samples.
3. Rank candidates by coefficient L1 complexity, number of variables, and deterministic serialization.
4. Evaluate candidates on a separate validation sample set.
5. Run the existing bounded falsification engine on explicitly supplied expanded-domain specifications; test discovered equalities against any newly returned counterexample witness.

## Assurance boundary
These are empirical patterns in finite samples. Holdout agreement and expanded-domain witness agreement are not universal invariants or proofs. No counterexample in a finite domain is not proof. The engine does not discover arbitrary nonlinear, modular, or quantified invariants. A mismatch falsifies the candidate for that observed witness; no automatic parent-claim rejection or promotion occurs. Human review is required.

## Validation
Run \`pytest tests/test_mathematical_invariants.py tests/test_mathematical_minimization.py tests/test_mathematical_falsification.py tests/test_counterexample_engine.py\`, then the full suite. Tests are authored; execution and CI status must be reported separately.
