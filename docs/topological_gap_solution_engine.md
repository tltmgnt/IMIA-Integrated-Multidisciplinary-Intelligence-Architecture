# Milestone 189 — Topological Gap-to-Solution Intelligence Engine

## Objective

Operationalize TGA-Ω as a deterministic structural comparison and research
planning layer. Compare a declared current mathematical state with a target
state, identify missing structures and evidence, emit theorem-bound gap
obligations, rank candidate research actions, and assess explicitly verified
gap reduction.

## Files

- `src/imia/topological_gap_solution_engine.py`
- `tests/test_topological_gap_solution_engine.py`
- `docs/topological_gap_solution_engine.md`

## State model

A `MathematicalState` binds problem ID, statement ID/version/digest, nodes,
edges, declared assumptions, evidence IDs, and explicitly verified obligation
IDs. Current and target states must refer to the exact same theorem version.

## Gap classes

- `MISSING_NODE`: target mathematical object absent from current graph.
- `MISSING_EDGE`: target dependency or relationship absent.
- `MISSING_ASSUMPTION`: target assumption not represented.
- `UNRESOLVED_OBLIGATION`: a declared obligation remains open or inconclusive.
- `MISSING_EVIDENCE`: target evidence artifact is not represented.

Each gap is deterministically identified and can be represented as a
statement-bound `GapObligation`.

## Research planning

Candidate `ResearchAction` records are ranked by a transparent heuristic:

`priority = (0.35 impact + 0.25 evidence + 0.25 criticality + 0.15(1-uncertainty)) * (1-risk) / cost`

This is a prioritization score, not a probability of success or theorem truth.
The engine ranks supplied candidate actions; it does not autonomously invent
mathematical strategies or execute experiments.

## Gap reduction

The reduction assessor compares stable gap identities. A gap disappearing
from a later graph is not automatically called verified. Closure requires an
explicit VERIFIED obligation record associated with the same gap. Newly
discovered gaps are counted separately. The reduction metric is operational
progress evidence, not proof validity.

## Integration boundaries

- Output can feed the existing proof-obligation closure and research campaign
  layers, but does not replace them.
- A structural target match is explicitly routed to formal verification.
- Lean execution, source inspection, authenticated execution provenance,
  independent replay, and mathematical review remain separate gates.
- The current model uses caller-declared target graphs and evidence IDs; it
  does not infer a complete target theorem topology.
- A declared VERIFIED obligation is only as trustworthy as its upstream
  verifier and provenance. This module does not independently validate it.

## Safeguards

Every report preserves:

- `proof_validity = NOT_VERIFIED`
- `theorem_resolution = NOT_ASSESSED`
- `claim_state_mutated = false`

No Millennium Problem solution is asserted.
