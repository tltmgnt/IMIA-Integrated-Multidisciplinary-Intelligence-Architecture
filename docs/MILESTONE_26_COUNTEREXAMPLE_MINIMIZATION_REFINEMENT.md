# Milestone 26 — Counterexample Minimization, Assumption Reduction & Conjecture Refinement Ω

## Objective
Make a bounded counterexample easier to inspect, identify a locally irreducible subset of encoded assumptions that admits the witness, and propose a witness-excluding refinement for bounded follow-up testing.

## Algorithms
- Witness minimization exhaustively searches the declared finite integer domain using (1) sum of absolute variable values, then (2) lexicographic tuple in sorted variable-name order. Completed search establishes minimality only within that domain and ordering; budget exhaustion is incomplete.
- Assumption reduction uses deterministic one-pass greedy deletion. The retained set is locally irreducible for this witness under that deletion order, not guaranteed globally minimum-cardinality.
- Refinement creates the disjunction that at least one variable differs from its witness coordinate. Since the existing engine accepts conjunctions of linear relations, the disjunction is expanded into 2n linear branches and each branch is searched.

## Governance
A counterexample in any branch rejects the candidate within the tested domain. All branches exhaustively searched without a witness yields only REFINEMENT_SURVIVES_BOUNDED_SEARCH. Incomplete or invalid branches require review. Every candidate is HYPOTHESIS_ONLY; no claim is accepted, rejected, or promoted automatically.

## Validation
Run pytest tests/test_mathematical_minimization.py tests/test_mathematical_falsification.py tests/test_counterexample_engine.py, followed by the complete suite. Tests are authored; this PR does not claim execution or CI success.
