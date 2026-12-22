# IMIA Milestone 30 — Autonomous Research Direction Discovery & Opportunity Generation Ω

## Purpose

Convert structured unresolved evidence gaps, cross-disciplinary connections, and contradiction findings into ranked candidate research directions with explicit provenance and epistemic limits.

## Workflow

1. Ingest unresolved gap records, cross-disciplinary connection records, and contradiction findings.
2. Generate candidate research questions using caller-provided questions or transparent templates.
3. Require declared disciplines, source references, six scoring dimensions, risk, and estimated cost.
4. Merge exact normalized question duplicates while preserving source references.
5. Suppress exact normalized matches to existing research directions.
6. Rank remaining directions by weighted declared benefit × (1 − risk) ÷ estimated cost.
7. Persist the report in an append-only SHA-256 hash-linked SQLite ledger.

## API

`ResearchDirectionOpportunityGenerator(path=":memory:")`

`discover(discovery_id, unresolved_gaps, cross_disciplinary_connections=None, contradiction_findings=None, existing_directions=None, scoring_weights, max_directions=25, now=None)`

Every candidate source record must include all six metrics (`novelty`, `impact`, `information_gain`, `feasibility`, `evidence_gap`, `urgency`), `risk`, positive `estimated_cost`, `disciplines`, and at least one `source_ref`. Weights must sum to one.

Also provides `verify_ledger()` and `close()`.

## Governance

Every output is `PROPOSED_NOT_AUTHORIZED`. The module does not accept hypotheses, execute experiments, launch campaigns, commit resources, or change claim/evidence state. Human review and explicit authorization are mandatory.

## Epistemic limits

- Generation is structured template-based synthesis, not autonomous semantic literature search or novel scientific inference.
- Scoring values and cost estimates are caller-supplied judgments.
- Exact normalized text matching is not semantic deduplication.
- Shared concept tags do not establish a common mechanism or causality.
- Ranking is a transparent heuristic, not a global optimum or scientific truth score.
- Literature review, expert assessment, preregistration, and independent validation remain necessary.

## Validation

Ten unit tests are authored for gap and cross-discipline generation, provenance-preserving deduplication, existing-direction suppression, ranking, invalid inputs, ledger integrity, and output limits. Tests must execute in repository CI before claiming a passing validation result.
