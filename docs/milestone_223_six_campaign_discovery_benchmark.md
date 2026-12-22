# IMIA Milestone 223 — Six-Campaign Discovery Quality Benchmark

## Objective
Measure the completeness and review quality of discovery dossiers across all six Millennium Problem campaigns using Milestone 222 outputs.

## Campaign-level metrics
- Dossier presence, hypothesis count, reviewed and pending counts.
- Human novelty classifications: distinct candidate, restatement, and unknown.
- Falsifiable-review count and evidence-supported causal-relation count.
- Analogy-only count, accepted-for-test count, and rejected/deferred count.
- Review coverage, novelty-resolution, falsifiability, and gate-pass percentages.

## Missingness and interpretation
A campaign with no dossier is reported as NO_DOSSIER, not zero-quality or failed research. A dossier with unreviewed hypotheses is AWAITING_REVIEW or PARTIALLY_REVIEWED. Percentages with zero denominators are reported as 0.0 and must be interpreted alongside counts. The benchmark never treats missing evidence as negative evidence.

## Scientific boundaries
This is a process-coverage benchmark, not a theorem-solving benchmark. Human novelty classifications are not independently verified; no comprehensive literature search, formal proof checking, experiment execution, or evidence authentication occurs here. The report preserves NOT_VERIFIED / NOT_ASSESSED / claim_state_mutated=False.

## Acceptance criteria
1. Exactly six expected campaign rows are emitted when using the default campaign set.
2. Missing dossiers are explicit and distinguishable from reviewed dossiers.
3. Duplicate, out-of-scope, cross-campaign, or digest-invalid dossiers are rejected.
4. Aggregates and per-campaign rates are deterministic.
5. Tampering with the report is detected by SHA-256 validation.
6. No theorem or proof state is changed.