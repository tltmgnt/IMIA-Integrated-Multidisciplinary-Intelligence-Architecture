# W26.10 — Sequential budget-aware experiment policy portfolios

## Purpose
Builds a finite adaptive policy tree. Each possible outcome branch conditions the next recommendation on the posterior implied by the supplied likelihood model. Budget, risk, minimum-information-gain and maximum-step stopping rules are explicit.

## Human authorization
Every candidate that may enter the policy requires a caller-supplied approval token. Missing approvals cause a wait state and are listed. Tokens are not authenticated; approver identity, scope, expiry and authority are not verified.

## Contract
The planner returns conditional branches, posterior distributions, expected information gain, net utility, budget remaining and stop reasons. A maximum node count bounds combinatorial expansion. An experiment appears at most once along any branch.

## Limitations
Branches are model-predicted possibilities, not observations. Costs, risks, likelihoods and approvals are caller declarations. The planner does not execute experiments, spend budget, validate measurements, establish causal effects or determine scientific truth. A separately governed executor must re-check authorization and conditions before acting.

## Acceptance
Tests cover conditional branching, missing approvals, budget and step limits, non-positive utility, invalid inputs and tree-size limits. Operational validation requires actual-cost reconciliation, outcome custody and preregistered held-out evaluation.
