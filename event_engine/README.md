# EIRE-Ω Eventuality Intelligence and Resilience Engine

EIRE-Ω is a fail-closed event-management subsystem for IMIA/PEA-Ω workflows.

## Implemented
- Immutable typed event records and explicit lifecycle transitions.
- Severity-based containment and escalation.
- Risk intervals when probabilities are supplied; unknown probabilities remain unquantified.
- Downstream dependency closure.
- Correlated-failure screening using declared sources, models, dependencies, and assumptions.
- Timezone-aware deadline checks.
- Append-only local SQLite journal with idempotent ingestion and ordered replay.
- Recovery preconditions requiring deterministic replay and external-effect reconciliation.
- Pairwise compound-event hypotheses for simulation.
- Human-governed claim-promotion gate and versioned event registry.

## Limits
The registry is not exhaustive. No detected event does not prove no event occurred. Metadata overlap is not a statistical dependence estimate; no overlap does not prove independence. Risk is a heuristic, not calibrated loss. SQLite is local transactional storage, not distributed consensus or cross-system atomicity. Recovery must not repeat unreconciled external effects.

## Run
~~~bash
python -m pytest tests/test_eire_omega.py
~~~

Import from imia.eire_omega.
