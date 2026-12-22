# IMIA Milestone 175 — Continuous Research Optimization and Strategy Adaptation

## Purpose

This module converts registered research actions and recorded evidence into a
transparent, budget-constrained planning portfolio. It uses evidence polarity,
outcome, reproducibility, dependency completion, expected uncertainty reduction,
research relevance, feasibility, exploration value, and resource cost.

## Scoring policy

The raw planning score is:

`0.25 relevance + 0.20 uncertainty reduction + 0.20 reproducibility
+ 0.15 dependency readiness + 0.10 execution feasibility
+ 0.10 exploration value - 0.25 contradiction penalty`

The efficiency score is raw score divided by declared resource units. The
reproducibility component is 1.0 for a recorded REPRODUCED outcome, 0.25 for
NOT_REPRODUCED, 0.0 for DIVERGENT, and 0.5 when no conclusive state is present.
These are policy heuristics, not probabilities.

## Adaptation and allocation

Actions are bound to exact problem/candidate/statement/version/source digests.
Dependencies must exist, be acyclic, and remain within the same candidate and
statement digest. Observations are append-only immutable records tied to the
action's exact statement/source binding.

Contradictions, divergent/inconclusive/blocked reproducibility, stale bindings,
uncompleted dependencies, completed actions, and failure-only histories block
automatic portfolio selection. Remaining actions are ranked by efficiency,
then raw score, then stable action ID. A deterministic greedy allocator respects
the declared resource budget.

## Limitations and proof boundary

Scores depend on caller-declared inputs and chosen weights. They do not predict
success, measure objective mathematical importance, or imply proximity to a
proof. The module does not generate hypotheses, execute experiments, launch
agents, inspect evidence artifacts, authenticate reviewers, or execute Lean.
It does not infer that a failed strategy disproves a conjecture.

Reports preserve proof_validity=NOT_VERIFIED,
theorem_resolution=NOT_ASSESSED, and claim_state_mutated=false.
