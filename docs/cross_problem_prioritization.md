# Cross-Problem Research Prioritization and Resource Allocation

## Purpose

Milestone 163 ranks explicitly declared research opportunities across the six open Millennium Problems. It helps teams decide which scoped research tasks to investigate under a finite resource budget. The solved Poincaré conjecture is excluded.

## Inputs

Each opportunity binds:
- A problem adapter ID, research track, and scoped question.
- Six planning dimensions in [0, 1]: structural gap, expected research value, uncertainty reduction, dependency readiness, evidence readiness, and execution feasibility.
- A positive estimated resource-unit cost.
- A description and SHA-256 digest of the evidence basis.

Scores are judgments supplied by researchers. The evidence digest preserves a reference to the declared basis but does not authenticate it or assess its mathematical quality.

## Scoring

Weighted merit:
`0.25*structural_gap + 0.20*expected_research_value + 0.20*uncertainty_reduction + 0.15*dependency_readiness + 0.10*evidence_readiness + 0.10*execution_feasibility`

Priority score is weighted merit divided by estimated resource units. A deterministic greedy heuristic selects tasks that fit the supplied budget in descending priority order.

## Outputs

The report contains a stable ranking, selected opportunity IDs, allocated and unallocated resources, problem coverage, uncovered open problems, and deterministic integrity digests.

## Limitations and safeguards

Scores are not objective measurements, and comparisons require consistent definitions and evidence standards. The greedy allocation is a heuristic, not an optimal portfolio solution. High priority does not mean a problem is close to being solved. No proof state or claim is promoted; this is planning metadata only.
