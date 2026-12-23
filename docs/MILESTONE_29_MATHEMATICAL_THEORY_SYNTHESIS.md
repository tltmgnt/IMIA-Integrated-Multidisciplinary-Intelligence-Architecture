# Milestone 29 — Autonomous Mathematical Theory Synthesis & Explanation Ω

## Objective
Synthesize candidate theories from surviving conjectures, expose structural relationships and contradictions, and evaluate explicit predictions while preserving provenance.

## Method
1. Verify the upstream conjecture-competition digest.
2. Exclude candidates eliminated by the prior competition.
3. Group surviving relations into connected components based on shared variables.
4. Attach caller-supplied assumptions and dependency edges.
5. Detect a narrow class of internal contradictions: identical affine equality left-hand sides assigned different constants.
6. Evaluate candidate relations on supplied prediction assignments and compare with optional expected outcomes.
7. Persist the result as digest-bound ProofRegistry evidence.

## Interpretation
Shared variables provide a structural grouping heuristic, not proof of causal dependence. Prediction agreement is only evaluation of encoded relations on supplied assignments. Contradictions are limited to the implemented equality pattern. A candidate theory remains a hypothesis; no claim is accepted or promoted.

## Validation
Run \`pytest tests/test_mathematical_theory.py tests/test_mathematical_competition.py tests/test_mathematical_invariants.py\`, followed by the full repository suite. Test authorship and execution must be reported separately.
