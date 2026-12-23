# Milestone 28 — Conjecture Competition, Ranking & Adversarial Elimination Ω

## Objective
Compare multiple empirical conjecture candidates under one reproducible protocol. Retain eliminated candidates and explain why they failed, rank bounded survivors, and preserve the complete competition as evidence.

## Method
- Accept candidate affine relations from prior invariant-discovery outputs.
- Evaluate each candidate against supplied training and independent validation assignments.
- Run the existing finite-domain integer counterexample engine on each declared expanded-domain specification.
- Challenge candidates against every returned counterexample witness.
- Eliminate candidates that fail a validation sample or an expanded-domain witness.
- Rank bounded survivors by deterministic weighted empirical support with a coefficient-complexity penalty.

## Scoring
Score = 0.35(training support) + 0.40(validation support) + 0.25(expanded-witness support) - 0.01(coefficient L1 complexity).

The score is a ranking heuristic, not a probability, confidence interval, proof metric, or scientific truth estimate. If no expanded-domain counterexample is found, expanded-witness support is unavailable and the candidate cannot become a bounded survivor solely on that basis.

## Governance
The winner is only the highest-ranked candidate among those surviving supplied bounded challenges. Eliminated candidates remain in the record. No theorem is established, no parent claim is rejected, and no TECT-X promotion occurs. Human review and formal verification remain necessary.

## Validation
Run \`pytest tests/test_mathematical_competition.py tests/test_mathematical_invariants.py tests/test_mathematical_minimization.py tests/test_mathematical_falsification.py tests/test_counterexample_engine.py\`, then the complete suite. Tests are authored; execution and CI results must be reported separately.
