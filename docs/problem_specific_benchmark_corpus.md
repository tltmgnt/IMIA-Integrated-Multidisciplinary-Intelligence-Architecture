# Milestone 152 — Problem-specific mathematical benchmark corpus

## Purpose

Create a statement-bound benchmark corpus for the seven Millennium Problem adapters. The corpus connects each benchmark case to an exact registered statement version from Milestone 151, its source provenance, assumptions, scope, problem-specific research tracks, required evidence, and the complete eight-stage benchmark pipeline.

## Corpus design

One case is created for each canonical adapter:
- Six open-problem research cases.
- One Poincare historical positive-control case.

The builder requires a registered statement for every adapter. It does not substitute adapter summaries for exact statements, and it does not invent authoritative source text. The caller is responsible for registering source material and exact statement wording through the formal statement registry.

Each case binds:
- Problem ID and canonical open/solved status.
- Statement ID, version, exact-text digest, source reference and source digest.
- Explicit assumptions and scope.
- Adapter-specific research tracks and required evidence.
- All eight canonical stages: ingestion, decomposition, candidate generation, scheduling, Lean execution, independent verification, certificate generation, and integrity assessment.

## Evaluation

The corpus evaluator joins a generic mathematical benchmark report to the exact expected case IDs. It identifies missing and unexpected cases, blocked and failed cases, and safety violations. A complete report is labeled `BENCHMARK_COMPLETE_FOR_REVIEW`, not theorem acceptance.

## Safety boundaries

- A corpus case is a benchmark contract, not a proof.
- Synthetic statement text in tests is only test data, not an authoritative Millennium Problem statement.
- The Poincare case is restricted to historical reconstruction, formalization, and positive-control evaluation.
- No stage is executed by the corpus builder or evaluator.
- The generic benchmark runner's evidence is caller-supplied.
- Proof validity remains `NOT_VERIFIED`; claim state is never mutated.
- Benchmark completion measures process/evidence coverage, not mathematical truth or discovery quality.

## Tests

```bash
python -m pytest tests/test_problem_benchmark_corpus.py
```

The tests use synthetic statement registrations and synthetic stage evidence. They test corpus integrity and evaluation behavior, not any Millennium Problem.

## Next milestone

Milestone 153 should connect independent reviewer and reproduction attestations to individual statement-bound corpus cases, preserving exact statement, source, candidate, and benchmark-report digests.
