# IMIA M44 — Autonomous Scientific Theory Testing, Prediction & Experimental Discrimination Ω

## Purpose

M44 makes competing scientific theories experimentally distinguishable by recording theory-linked predictions, freezing preregistered protocols, preserving observations, and evaluating observed outcomes against predictions.

It is a research-governance and evidence-recording component. It does not execute laboratory procedures, run physical experiments, authenticate instruments or datasets, or establish scientific truth.

## Workflow

1. Register version-bound predictions for at least two candidate theories. Each prediction declares its theory revision and digest, target variable, outcome space, probability distribution, assumptions, basis, and issue time.
2. Preregister an experiment protocol. It must bind at least two predictions that share an outcome space. The frozen protocol includes hypothesis, method, measurement plan, analysis plan, deviation policy, and preregistration metadata.
3. Record an observation only against an existing preregistered protocol. Preserve measurement reference, provenance, observer, timestamps, and deviations.
4. Analyze the observation against the frozen prediction snapshots. Report the probability each theory assigned to the observed outcome and the corresponding negative log likelihood where defined.
5. Use pairwise total-variation distance between predictive distributions as a design aid for identifying potentially discriminating experiments. This is not a complete experimental-design optimizer.
6. Route interpretation, replication, safety review, and theory revision through their separately governed processes.

## Scientific safeguards

- Prediction is not observation; simulation is not empirical confirmation.
- Protocols snapshot prediction digests before outcomes are recorded.
- Observations are explicitly marked not independently authenticated.
- Deviations are retained and disclosed in analysis.
- Zero-probability observations flag model-data tension; they do not automatically falsify a theory.
- Likelihood comparisons are conditional on supplied predictions and declared outcome spaces.
- No automatic theory ranking, rejection, revision, or claim-status change.
- The design aid does not account for feasibility, safety, cost, confounding, statistical power, or measurement error.
- Event history is append-only and hash-linked.

## API

- `register_prediction(prediction)`
- `preregister_protocol(protocol)`
- `record_observation(...)`
- `analyze_observation(observation_id)`
- `rank_experiment_discrimination(prediction_ids)`
- `verify_event_ledger()`

Run focused tests:

```bash
pytest -q tests/test_autonomous_scientific_experimental_discrimination.py
```

Tests are authored; repository CI must execute them before merge. M44 does not claim experimental results or solve any open scientific or mathematical problem.
