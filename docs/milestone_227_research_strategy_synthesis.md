# IMIA Milestone 227 — Cross-Problem Research Strategy Synthesis and Experiment Portfolio Optimization

## Purpose
Create a deterministic, auditable advisory portfolio that ranks candidate experiments across the six Millennium Problem campaigns and selects a budget/time-bounded subset for human review.

## Inputs and gates
- Validated six-campaign discovery benchmark (Milestone 223).
- Validated iterative re-challenge convergence portfolio (Milestone 226).
- Candidate experiment records with a target campaign, hypothesis, question, protocol reference, explicit evidence gaps, prerequisites, estimated cost and duration, information gain, feasibility, risk, cross-problem reuse, and human priority.
- Only hypotheses explicitly marked `STABILIZED_FOR_REVIEW` in Milestone 226 can pass the hypothesis gate. This is workflow eligibility, not proof acceptance.

## Ranking
Priority score (0–100):
`0.30 × expected information gain + 0.20 × feasibility + 0.15 × (100 − risk) + 0.15 × cross-problem reuse + 0.20 × human priority`.

Candidates are deterministically ordered by score per estimated cost, then score, then candidate ID. A greedy selection respects budget, duration, candidate-count capacity, and prerequisite IDs. This is a heuristic, not a globally optimal portfolio solver.

## Outputs
Per-candidate score components, eligibility, blockers, selection/defer status, estimated resource use, campaign coverage, selected IDs, and source digests.

## Safety and interpretation
- Selection is advisory and requires human review.
- The engine does not run experiments, authenticate evidence, verify protocol quality, or establish independence.
- Cost, duration, feasibility, risk, and information-gain estimates are supplied by callers.
- Cross-problem reuse is a prioritization factor, not evidence that a method transfers successfully.
- Workflow stabilization and strategy selection do not prove any Millennium Problem.
- Proof invariant remains `NOT_VERIFIED`, `NOT_ASSESSED`, `claim_state_mutated=false`.

## Validation
Eleven synthetic tests cover selection, budget/time limits, stabilization and evidence-gap gates, duplicates, campaign validation, prerequisites, capacity, digest integrity, and proof-state protection. Test execution must be confirmed separately.
