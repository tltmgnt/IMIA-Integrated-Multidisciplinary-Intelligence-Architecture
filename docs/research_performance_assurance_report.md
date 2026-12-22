# Milestone 154 — Research Performance Evaluation and Final Assurance

## Purpose

Create a deterministic final report that joins the statement-bound benchmark corpus (152), generic mathematical pipeline results, corpus evaluation, and independent review/reproduction assessment (153). The output is a research workflow assurance summary, not a theorem proof certificate.

## Inputs and exact bindings

The builder requires:
- A `ProblemBenchmarkCorpus`.
- Its `BenchmarkReport`, including one result for every corpus case.
- The `CorpusEvaluation` whose corpus digest and benchmark report digest match those exact inputs.
- The `IndependentReviewReproductionReport` whose benchmark ID, corpus digest, benchmark report digest, and case coverage match.

It rejects duplicate/missing/extra case IDs, mismatched statement identities or versions, and mismatched report digests. It validates the upstream review/reproduction report before aggregation.

## Per-problem output

For each of the seven adapters, the report records:
- Problem identity, open/solved status, and benchmark mode.
- Pipeline outcome and counts of PASS, FAIL, BLOCKED, and SKIPPED stages.
- Stage completion rate and evidence-bearing stage coverage.
- Explicit status of the formal-integrity-assessment pipeline stage.
- Independent review and reproduction statuses.
- Unresolved issues and a per-problem digest.

The six open problems remain classified as open research cases. The Poincaré Conjecture remains a historical solved positive control.

## Aggregate metrics

The report provides transparent counts and rates: completed/blocked/failed cases, safety violations, mean stage completion, mean evidence coverage, required/passed/evidence-bearing stage totals, review-ready cases, reproduced cases, challenges, rejections, externally-review-ready cases, and unresolved issue count.

No weighted composite score is used. A weighted score could conceal a failed proof obligation behind unrelated high scores.

## Final workflow statuses

- `RESEARCH_ASSURANCE_READY_FOR_EXTERNAL_REVIEW`: every corpus case has a completed evidence-bearing benchmark, PASS at the formal-integrity-assessment stage, the configured independent-review threshold, and reproduced evidence.
- `INCOMPLETE`: one or more required evidence or workflow conditions are missing.
- `CHALLENGED`: at least one case has a matching challenge.
- `REJECTED`: a rejection, failed benchmark, or safety violation is present.

These statuses describe workflow readiness only. Even a fully ready report does not claim the theorem is true, prove a Millennium Problem, or constitute final mathematical acceptance.

## Integrity and safety

- Deterministic SHA-256 digests protect per-problem summaries and the aggregate report.
- The validator recomputes summary digests, counts, rates, and final status.
- `proof_validity=NOT_VERIFIED` and `claim_state_mutated=false` are invariant.
- The module does not execute Lean, provision or inspect actual reproduction environments, authenticate reviewers, validate institutional independence, or independently verify mathematical arguments.
- Caller-supplied evidence and upstream attestations remain subject to their own trust limitations.
- Synthetic tests validate software behavior only, not mathematical truth.

## API

- `build_research_performance_assurance_report`
- `validate_research_performance_assurance_report`
- `ResearchPerformanceAssuranceReport`
- `ProblemAssuranceSummary`
