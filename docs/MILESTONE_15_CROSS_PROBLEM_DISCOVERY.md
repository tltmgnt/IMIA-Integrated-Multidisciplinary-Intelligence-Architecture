# Milestone 15 — Autonomous Scientific Results Analysis & Cross-Problem Discovery Engine Ω

## Objective

Compare reproducible computational experiment packages to find recurring encoded
mathematical structures, rank weaker structural resemblances, and flag result
disagreements that warrant investigation.

## Input contract

The engine accepts Milestone 14 execution packages. A package is included only
when its outer execution digest and embedded experiment record pass the existing
integrity checks and deterministic replay. Duplicate package digests are rejected.
The problem definition is recovered from the retained run artifact; caller labels
are not treated as evidence.

## Analysis

- **Exact structure:** canonical variable bounds, objective direction and
  coefficient vector, plus sorted constraint senses, coefficient vectors, and RHS.
- **Structural resemblance:** Jaccard similarity over coarse features such as
  variable count, bound widths, objective direction, and constraint senses.
  This is a discovery ranking heuristic, not mathematical equivalence.
- **Recurring structure:** two or more validated packages share an exact structure digest.
- **Contradiction candidate:** identical encoded structures have differing
  recorded candidate status, objective value, or assignment. This flags an
  investigation; it does not prove falsification or explain the discrepancy.
- **Hypothesis proposal:** a question about whether a recurring pattern transfers
  across contexts, always marked PROPOSED and NOT_EVALUATED.

## Epistemic and scientific boundaries

The engine does not infer causal relationships, scientific laws, or domain meaning.
It cannot establish that two differently encoded problems represent the same
real-world mechanism. A structural resemblance is not equivalence; a result
disagreement may arise from changed execution conditions, software, or encoding.
Human expert review and a preregistered held-out test are required before any
scientific interpretation. The module is limited to IMIA's bounded integer
optimization execution packages and deterministic replay.

## Validation

Run:

```bash
pytest tests/test_cross_problem_discovery.py tests/test_experiment_execution.py
pytest
```

Tests cover exact grouping, non-equivalence of merely similar inputs, rejection
of tampered packages, duplicate rejection, and empty input. Tests are authored
in this PR; CI must execute them before merge.
