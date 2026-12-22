# IMIA Milestone 21 — Discriminating Experiment Design Ω

## Purpose
Convert a structured cross-claim conflict into ranked, testable experiment proposals. The caller supplies competing hypotheses, prior probabilities, candidate outcomes, and conditional outcome likelihoods.

## Method
Prior entropy is H(H) = -Σ p(h) log₂ p(h). For each outcome y, p(y) = Σ p(h)p(y|h). Expected information gain is prior entropy minus the outcome-probability-weighted posterior entropy.

Ranking heuristic: adjusted utility per cost = EIG × feasibility × (1 − risk) / cost.

Priors must sum to one. Each hypothesis's likelihoods over the common outcome set must sum to one. Cost is positive; feasibility and risk lie in [0,1].

## API
DiscriminatingExperimentDesigner.design accepts a finding ID, claim IDs, hypothesis IDs, priors, candidate experiment specifications, and optional provenance. Each candidate includes its question, measured variables, controls, measurement method, outcome likelihoods, cost, feasibility, and risk. Reports include outcome probabilities, EIG in bits, adjusted score, and deterministic ranking.

## Governance and evidence boundaries
- Designs remain PROPOSED_NOT_EXECUTED; no runner is invoked.
- No evidence record is created or changed.
- No claim state is transitioned.
- Human protocol review is required before execution.
- Reproduction and evidence-registry integration remain explicit downstream operations.

## Audit
Reports use an append-only SQLite table and SHA-256 hash chain. This is tamper-evident within the application model, not tamper-proof against privileged database replacement.

## Limitations
Priors, likelihoods, costs, feasibility, risk, variables, controls, and measurement descriptions are caller-supplied. The engine does not validate scientific plausibility, estimate parameters from data, infer hypotheses from prose, prove causal identification, or establish scientific truth. EIG is conditional on the declared model.
