# IMIA M44 — Autonomous Scientific Theory Competition, Prediction & Experimental Discrimination Ω

## Purpose
M44 connects M43 versioned theory evaluations to explicit predictions and candidate experiments. It asks whether declared predictions from competing theories imply distinguishable observable outcomes under the same stated conditions.

## Workflow
1. Register a prediction against an existing M43 theory evaluation. The evaluation must bind the exact theory ID and revision.
2. Record observable, conditions, method, possible outcomes, assumptions, and a falsification criterion.
3. Select two or more predictions from distinct theories that share the same observable and conditions.
4. Compare declared outcome sets pairwise. Disjoint portions are identified as candidate discriminators; identical outcome sets are not discriminating on the declared outcomes.
5. Register a proposed experiment with protocol, controls, measurable endpoint, safety constraints, rationale, and source prediction digests.
6. After an experiment is actually performed, record the supplied observation, evidence references/digests, execution record, deviations, observer, and verification status.

## Interpretation and guardrails
- Predictions are labelled \`PREDICTION_NOT_OBSERVATION\`.
- Plans are labelled \`PROPOSED_NOT_EXECUTED\`; the engine does not run an experiment.
- A plan's discrimination label is set-theoretic comparison of caller-declared outcome sets, not statistical power or expected information gain.
- Outcomes are \`OBSERVATION_RECORDED_NOT_ADJUDICATED\`; M44 does not decide which theory wins, update M43 theory status, revise a theory, or change M41 claim states.
- Evidence verification labels and execution references are caller-supplied and not independently authenticated.
- No power calculation, sample-size estimation, causal inference, safety certification, model simulation, or scientific truth determination is performed.

## Persistence
Predictions, experiment plans, and recorded outcomes are immutable SQLite records with SHA-256 digests. Events are append-only and hash chained. These local integrity controls do not authenticate external identities or evidence sources.

## API
- \`register_prediction(...)\`
- \`design_discriminating_experiment(...)\`
- \`record_observed_outcome(...)\`
- \`get_prediction(prediction_id)\`
- \`get_experiment(experiment_id)\`
- \`get_outcome(outcome_id)\`
- \`verify_event_ledger()\`

Run focused tests:
\`\`\`bash
PYTHONPATH=src pytest -q tests/test_autonomous_scientific_theory_competition.py
\`\`\`
