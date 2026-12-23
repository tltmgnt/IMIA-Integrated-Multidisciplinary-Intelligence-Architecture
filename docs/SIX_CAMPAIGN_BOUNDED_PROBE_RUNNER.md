# IMIA Six-Campaign Bounded Probe Runner Ω

## Purpose

This milestone adds an executable orchestration path that runs one deterministic,
small bounded-integer proxy instance under each of the six stable campaign IDs.
Each experiment is recorded by the existing experiment API and replayed through
the repository's deterministic replay path.

## Run

```python
from imia.six_campaign_runner import run_six_campaign_cycle

result = run_six_campaign_cycle(
    "cycle-2026-12-23-a",
    output_dir="artifacts/six_campaigns",
)
print(result["status"])
```

Orchestrator output is JSON and includes six campaign dossiers, retained run
artifacts, experiment digests, candidate results, verification records, replay
results, and explicit limitations.

## What this does

- Executes six bounded integer optimization instances.
- Uses the existing IMIA workflow to enumerate finite integer search spaces.
- Replays each experiment and compares the deterministic result projection.
- Produces one cycle artifact with per-campaign dossiers and a cycle digest.
- Keeps scientific discovery, solution, and theorem verification claims false.

## What this does not do

The six probe families are labels for synthetic toy optimization instances.
They do not implement the mathematics or domain-specific computational
experiments for the Riemann Hypothesis, Navier–Stokes existence and smoothness,
Yang–Mills mass gap, Hodge conjecture, Birch–Swinnerton-Dyer conjecture, or
P versus NP. A successful run verifies only the encoded finite optimization
instance and its deterministic replay. It is not evidence for or against any
of the six target statements.

Cross-campaign scientific synthesis is intentionally marked
`NOT_PERFORMED`: common output structure from a shared toy engine is not a
scientific discovery.

## Acceptance checks

- Exactly six known campaign IDs are executed once each.
- Each dossier includes its original run artifact and experiment digest.
- Every replay result is retained, including failures.
- Invalid cycle IDs, campaign IDs, and execution budgets are rejected.
- No code path sets `scientific_discovery_claim`, `solution_claim`, or
  `theorem_verified` to true.

Tests use synthetic fixtures and do not constitute scientific evidence.
