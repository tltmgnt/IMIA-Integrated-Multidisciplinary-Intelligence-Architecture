# Experiment design and selection v1

Schema: `imia.experiment-design-proposal.v1`

## Purpose

W3.13 adds a transparent ranking layer over explicitly supplied
`ComputationalExperimentSpec` candidates. It records each candidate's
hypothesis linkage, assumptions, variables, expected outcomes, measured
outputs, estimated cost and caller-declared assessment dimensions.

## Selection

The deterministic heuristic is:

```text
score = 0.35 × expected_information_gain
      + 0.25 × hypothesis_relevance
      + 0.25 × execution_feasibility
      - 0.10 × risk
      - 0.05 × normalized_cost
```

Each assessment dimension is a finite value in [0, 1]. Normalized cost is
min(1, estimated_cost / budget), or 1 when budget is zero. Eligible candidates
must fit the supplied budget and meet the caller's minimum score. Ordering is
descending score, then ascending estimated cost, then candidate ID.

## Important epistemic boundary

These are declared heuristic assessments, not measured or calibrated
information gain, probabilities, or scientific confidence. The system does
not infer a valid mathematical problem encoding from a natural-language
hypothesis. A caller must supply the bounded problem, assumptions, variables,
outcomes and measurable outputs. Ranking does not execute the selected
candidate; a separate approval/scheduler/execution step is required.

The selected candidate is a proposal. Its execution remains constrained by
W3.12's existing bounded-integer engine and deterministic replay contract.
No result is automatically promoted to a finding or accepted claim.

## Limitations

- No autonomous external data retrieval, stochastic experiment generation,
  laboratory or physical-world execution.
- Scores can reflect caller bias and require later calibration against outcomes.
- Cost is the declared scheduler budget unit, not measured compute or money.
- A replayed computational result does not validate the scientific model,
  assumptions or real-world correspondence.
