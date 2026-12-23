# M65 — Scientific Experiment Design and Information Gain Ω

## Purpose
M65 converts competing hypotheses into a transparent, budget-constrained experiment shortlist. It estimates expected uncertainty reduction under an explicit prior and likelihood model.

## Inputs
The caller supplies non-negative hypothesis prior weights; each experiment supplies discrete outcomes and a complete likelihood table P(outcome | hypothesis), plus cost, risk in [0,1], feasibility, and rationale. For each hypothesis, outcome likelihoods must sum to one.

## Method
Expected information gain is mutual information: I(H;O) = H(H) - sum_o P(o) H(H|o). For a set of experiments, M65 computes joint-outcome information gain under conditional independence given each hypothesis. A greedy selector chooses the highest marginal information gain net of configured cost and risk penalties, subject to budget. The joint outcome space is capped at 4096 combinations.

Outputs include marginal gains, cost, risk, rationale, prior entropy, expected remaining entropy, and assumptions. If no candidate has positive utility, this is reported explicitly.

## Observed outcomes
The update operation records an observed outcome for a selected experiment and calculates a Bayesian posterior from the original design prior and supplied likelihood table. It does not sequentially chain multiple observations. The posterior is model-conditional, not proof, causal identification, or claim promotion.

## Persistence and boundaries
SQLite stores design payloads and observed outcome/posterior records. M65 does not execute experiments, verify measurements, authenticate provenance, or update M57/M58 claim lifecycle states. Priors, likelihoods, costs, risk, feasibility, and observations are caller-provided and require external validation.

## Tests
Regression tests cover budget-constrained selection, information gain, Bayesian updating, invalid probabilities, impossible outcomes, persistence, and no-design status. Tests are added here; execution and CI must be independently verified.
