# IMIA Milestone 29 — Autonomous Research Strategy Learning Ω

## Purpose

Calibrate research-portfolio scoring strategy against historical predictions and observed outcomes. The engine identifies bounded associations between scoring dimensions and prediction residuals, then emits an auditable proposal for human review.

## Workflow

1. Supply historical records with unique observation IDs, predicted and observed outcome values on the same declared 0–1 scale, and the six portfolio dimension scores.
2. Supply the current six optimizer weights (which must sum to one).
3. Require a configurable minimum sample count.
4. For each dimension, compute feature variance and covariance with signed prediction residuals.
5. Convert eligible signals into bounded updates, then project the result onto a bounded simplex: weights remain nonnegative, sum to one, and each dimension's final change stays within the configured cap.
6. Persist the proposal in an append-only SHA-256 hash-linked SQLite event ledger.
7. Record an explicit human review decision. Approval is a governance record only; this module does not mutate optimizer configuration or adopt weights.

## API

`AutonomousResearchStrategyLearner(path=":memory:")`

- `learn(strategy_id, observations, current_weights, minimum_observations=8, learning_rate=0.25, max_weight_delta=0.05, ridge=0.05, minimum_feature_variance=1e-6, now=None)`
- `record_review(report_id, reviewer_id, decision, rationale, now=None)`
- `verify_ledger()`
- `close()`

Each observation contains `observation_id`, `predicted_value`, `observed_value`, `dimension_scores` (all six optimizer dimensions), and optional `domain`.

## Interpretation and controls

- Positive covariance between a dimension and residual (observed minus predicted) can increase its proposed weight; negative covariance can decrease it.
- This is a transparent calibration heuristic, not causal inference, a learned scientific law, or proof of objective research value.
- The caller must ensure comparable, preregistered outcome definitions and appropriate time horizons.
- Minimum sample and feature-variance gates prevent unsupported updates; ridge regularization and per-dimension bounds limit sensitivity.
- Domain counts are descriptive. They do not correct selection bias or establish external validity.
- The proposal and review are tamper-evident within the local ledger, not authenticated or tamper-proof.
- Human identity, reviewer authority, independent outcome verification, and any eventual optimizer configuration change belong to the deployment governance layer.
- No portfolio is reoptimized, resources committed, project started, or claim/evidence state changed.

## Validation

Nine unit tests cover bounded normalized proposals, insufficient history, constant features, input validation, duplicate IDs, review gating, and ledger integrity. They are authored but must be run in the repository environment/CI before claiming test success.
