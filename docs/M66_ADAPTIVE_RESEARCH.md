# M66 — Adaptive Experimental Research Ω

## Objective
M66 closes the iterative loop between hypothesis uncertainty, experiment selection, observed outcomes, and the next experiment recommendation.

## Workflow
1. Start a persistent session with competing-hypothesis prior weights, candidate likelihood models, costs, risk, feasibility, and a total budget.
2. Recommend the highest-utility unplanned experiment using expected information gain under the current posterior.
3. Record the outcome of that recommended experiment.
4. Apply a sequential Bayesian update to the current posterior, record the event, and account for experiment cost.
5. Recompute the next recommendation from the updated posterior and remaining budget.

## Assurance and mathematical assumptions
For each candidate, likelihoods P(outcome | hypothesis) must be complete and sum to one per hypothesis. Expected information gain is mutual information between hypothesis and outcome. The update uses Bayes' rule and the current posterior, so successive observations are sequential rather than repeatedly restarting from the original prior.

All priors, likelihoods, costs, risks, feasibility declarations, outcomes, and provenance references are caller supplied. Conditional independence of successive experiment outcomes given a hypothesis is assumed by the supplied likelihood model; dependencies not represented in that model can invalidate the update. A provenance string is only a reference, not authenticated evidence.

## Persistence and boundaries
SQLite stores session state, planned/observed experiment status, and ordered event history. Experiments must be recommended before they can be observed and cannot be observed twice. M66 does not run experiments, authenticate measurements, independently verify provenance, establish causality, prove hypotheses, or promote scientific claims.

## Tests
Regression tests cover sequential updating, adaptive recommendation, preservation of surprising outcomes, plan/observation constraints, persistence, and budget exhaustion. Test execution and CI remain separate acceptance gates.
