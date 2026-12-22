# IMIA Milestone 226 — Iterative Hypothesis Re-Challenge and Convergence Tracking

## Objective
Connect human-authored revisions from Milestone 225 to fresh independent challenges and maintain a tamper-evident, bounded lineage of research-cycle decisions.

## Inputs
- A validated Milestone 225 `HypothesisRefinementPortfolio`.
- Fresh `RechallengeSubmission` records carrying a hypothesis and lineage ID, iteration, parent-cycle digest, prior-revision digest, revised statement/scope/assumptions, challenge outcome, protocol, independent reviewer and independence attestation references, evidence, counterexamples, assumption failures, unresolved gaps, human decision, rationale, and timestamp.

## State interpretation
- `ACTIVE`: fresh challenge recorded and work remains active.
- `RECHALLENGE_REQUIRED`: counterexample, assumption failure, inconclusive result, or blocked outcome requires another cycle.
- `STABILIZED_FOR_REVIEW`: a human explicitly terminates iteration after a surviving challenge.
- `WITHDRAWN` / `DEFERRED`: explicit human termination decisions.
- `NON_PROGRESS`: repeated revision, repeated counterexample, or unchanged scope and assumptions after an adverse result.
- `BUDGET_LIMIT`: configured maximum iteration count reached.

## Controls
- Iteration budget is bounded (maximum 12).
- Each cycle links to its parent digest and prior revision digest.
- Duplicate lineage/iteration records are rejected.
- Repeated revision digests and counterexample references are surfaced as non-progress signals.
- Stabilization requires a fresh surviving challenge and an explicit human decision.
- Evidence, reviewer, and attestation references are caller-supplied identifiers, not authenticated credentials.
- The engine records outcomes; it does not execute challenge protocols or independently establish reviewer independence.

## Proof and research boundary
Workflow stabilization is not mathematical convergence, theorem truth, proof validity, or proof acceptance. The invariant remains `proof_validity=NOT_VERIFIED`, `theorem_resolution=NOT_ASSESSED`, and `claim_state_mutated=false`. A surviving challenge only permits human review of the research candidate.

## Tests
Synthetic tests cover successful stabilization, adverse outcomes, missing references, blocked outcomes, missing submissions, duplicate cycles, iteration budgets, non-progress detection, digest tampering, and proof-state protection. Tests are authored but must be executed in the repository CI/runtime before being reported as passing.
