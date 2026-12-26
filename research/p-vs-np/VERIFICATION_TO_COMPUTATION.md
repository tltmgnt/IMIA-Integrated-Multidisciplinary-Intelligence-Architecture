# Verification-to-Computation Track

## Question

Given a polynomial-time verifier V(x,y) and polynomial witness bound p(|x|), can additional structure on a specified problem family yield an efficient deterministic decision procedure without assuming P=NP?

The general NP verifier definition does not itself provide such an algorithm: exhaustive witness search may be exponential.

## Routes

- algebraic or combinatorial structure in witness constraints;
- decomposition algorithms with proven width parameters;
- correctness-preserving symmetry reduction;
- dynamic programming over explicitly bounded decompositions;
- search-to-decision and self-reducibility with assumptions stated;
- average-case algorithms kept distinct from worst-case P.

## Proof obligations

Prove completeness, soundness, preprocessing correctness, total runtime in original input length, decomposition validity, and the exact worst-case or average-case scope. State whether the result applies to general SAT or only a restricted family.