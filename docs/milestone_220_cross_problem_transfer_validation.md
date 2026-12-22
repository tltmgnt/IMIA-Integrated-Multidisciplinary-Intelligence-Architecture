# IMIA Milestone 220 — Cross-Problem Transfer Validation and Experiment Engine

## Objective

Convert accepted cross-problem method-transfer proposals into controlled, target-specific experiment records. Evaluate whether the transferred method improves, fails to improve, regresses, or produces a counterexample relative to a defined baseline.

## Preconditions and experiment plan

An experiment can be created only from a Milestone 219 transfer in `ACCEPTED_FOR_REUSE`. The target campaign must match the transfer. Plans require a hypothesis, protocol reference, baseline definition, metric, bounded acceptance threshold, control strategy, preregistration reference, and timestamp.

## Lifecycle

`PLANNED → RUNNING → COMPLETED → INDEPENDENTLY_REPRODUCED → CLOSED`

An experiment may also end as `INCONCLUSIVE`. Result outcomes are `IMPROVED`, `NO_IMPROVEMENT`, `REGRESSED`, `COUNTEREXAMPLE_FOUND`, or `INCONCLUSIVE`. A counterexample outcome requires at least one explicit counterexample reference. A reported improvement cannot be closed until a separate independent-reproduction reference is recorded.

## Portfolio reporting

The portfolio counts outcomes and states, reports improved and regressed/counterexample results, and counts independently reproduced findings. Records and portfolio summaries are SHA-256 content-addressed and validated against their referenced transfer records.

## Boundaries

- This module records experiment plans and caller-reported results; it does not execute scientific experiments or independently verify results.
- Evidence references and preregistration identifiers are caller-supplied, not authenticated.
- Independent reproduction is a distinct recorded event, not proof that independence was genuine.
- A method's measured performance does not prove a theorem. The invariant remains `proof_validity=NOT_VERIFIED`, `theorem_resolution=NOT_ASSESSED`, and `claim_state_mutated=False`.
