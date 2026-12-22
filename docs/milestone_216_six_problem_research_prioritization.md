# IMIA Milestone 216 — Six-Problem Research Prioritization and Resource Allocation

## Objective

Convert the six-problem evidence portfolio into a transparent, dependency-aware research work queue. The engine ranks proposed tasks and allocates explicitly budgeted resources without inferring mathematical solvability or proof acceptance.

## Scoring model

Each task supplies five bounded inputs in [0, 1]:

- Impact: expected contribution to a research objective.
- Urgency: time sensitivity.
- Information gain: expected reduction in uncertainty.
- Risk reduction: expected reduction in a named research or verification risk.
- Feasibility: estimated practicality under current constraints.

The transparent weighted score is:

`Base = 100 × (0.25 Impact + 0.20 Urgency + 0.20 InformationGain + 0.20 RiskReduction + 0.15 Feasibility)`

Dependency leverage is `1 + min(0.5, 0.1 × downstream_task_count)`. The displayed priority score is Base multiplied by this leverage. Scores are ordinal planning signals, not probabilities or guarantees.

## Allocation behavior

- Each task declares resource requirements (for example, compute hours and reviewer hours).
- The caller supplies available capacity and completed task IDs.
- The dependency graph is validated for unknown dependencies and cycles.
- Only tasks whose dependencies are completed or already allocated can be selected.
- A deterministic greedy allocator selects the highest-priority currently ready task that fits remaining capacity.
- Tasks that do not fit are deferred with an explicit reason; dependents remain blocked until prerequisites are completed or allocated.
- Ties are resolved by task ID.

## Safety and limitations

Inputs are estimates supplied by the research team; the engine does not estimate them from evidence. Resource units must be consistent within each plan. Greedy allocation is deterministic but is not a globally optimal multi-dimensional knapsack solver. The score weights should be calibrated and reviewed before operational use.

The plan always retains:
- `proof_validity = NOT_VERIFIED`
- `theorem_resolution = NOT_ASSESSED`
- `claim_state_mutated = false`

A high priority score, selected task, or completed work item is not evidence that a Millennium Problem is solved.

## Validation

Ten synthetic tests are included for ranking, capacity limits, dependency ordering and blocking, completed prerequisites, cycle and unknown-dependency rejection, score/resource validation, and plan-integrity checks. Tests are authored but must be executed by CI before being described as passing.
