# IMIA Milestone 23 — Causal Inference & Statistical Evidence Analysis Ω

## Scope
Provides a reproducible statistical analysis module for binary-treatment, numeric-outcome studies. It validates a user-supplied directed acyclic graph (DAG), checks observed overlap within declared adjustment strata, estimates a stratified standardized average treatment effect (ATE), reports a normal-approximation 95% interval, and computes a caller-bounded additive unmeasured-confounding sensitivity envelope.

## Estimator
For stratum s, estimate the mean difference between treated and control observations. The standardized estimate is the sum of stratum differences weighted by each stratum's share of the observed sample. The standard error uses the corresponding weighted within-stratum variance terms.

## Required inputs
- Binary treatment indicator and numeric outcome.
- Row-level observations.
- Declared measured covariates and adjustment variables.
- DAG nodes and directed edges.
- Preregistered analysis plan.
- Optional maximum absolute additive bias bound.

## Validation
Rejects cyclic DAGs, missing graph nodes, duplicate edges, invalid treatment values, non-finite outcomes, absent treatment arms, and observed adjustment strata without both arms.

## Interpretation boundary
A DAG that passes acyclicity validation is not thereby a correct causal model. Causal interpretation still requires consistency, conditional exchangeability, positivity, and an appropriate interference assumption. Exchangeability is not testable from observed data alone. The engine labels the result associational unless identification assumptions are justified by study design and expert review.

## Limitations
The implementation is intentionally narrow: binary treatment, continuous numeric outcome, discrete exact-match adjustment strata, independent observations, and a normal-approximation interval. It does not implement propensity scores, instrumental variables, difference-in-differences, survival analysis, clustered inference, multiple imputation, or automated causal discovery. The additive sensitivity bound is caller-supplied and does not exhaust possible unmeasured-confounding structures.

## Governance
Analysis reports are stored in an append-only SQLite table with a SHA-256 hash chain. Reports do not mutate evidence registries or claim states and do not independently establish scientific truth.
