# M68 — Autonomous Research Question Generation Ω

## Purpose

M68 converts explicitly registered unresolved research records into ranked,
testable candidate questions. It provides a bridge from discovery outputs to
the experiment-design and campaign layers. "Autonomous" here means that the
system can structure, rank, retain, and route supplied gaps without requiring
a person to write each question manually. It does **not** mean that the engine
independently discovers that a gap exists.

## Input contract

Each unresolved item contains:
- stable caller-supplied `id`, `kind`, `description`, and `domain`;
- caller assessments in [0, 1] for novelty, uncertainty, feasibility, and
  expected information gain;
- optional `evidence_needed` and `source_refs` lists.

Kinds are `evidence_gap`, `contradiction`, and `uncertainty`. Invalid or
incomplete records fail closed with `ResearchQuestionError`.

## Generation and ranking

A deterministic question template is selected by gap kind. The default
priority is:

```
priority = 0.20 novelty
         + 0.25 uncertainty
         + 0.20 feasibility
         + 0.35 information_gain
```

Weights are normalized and may be replaced by caller-supplied non-negative
weights. The complete score vector and normalized weights are persisted with
each candidate. This score is a transparent prioritization heuristic, not a
probability, objective novelty measure, or scientific-quality certificate.

## Governance and persistence

SQLite stores candidate text, source identifiers, rationale, requested
evidence, provenance references, scores, weights, priority, lifecycle status,
and ordered generation/rejection events. Rejected questions remain queryable
with their reason; they are not silently deleted. Only candidates may be
rejected, and a non-empty reason is required.

The public API is `ResearchQuestionGenerator(path)`, `generate(campaign_id,
unresolved_items, weights=None)`, `reject(question_id, reason)`,
`get(question_id)`, `list_questions(campaign_id=None)`, and
`history(question_id=None)`.

## Integration path

- M63 campaign orchestration can provide unresolved records as campaign inputs.
- M64 hypothesis evolution can supply underdetermined comparisons and
  prediction disagreements.
- M65/M66 can consume selected questions after an explicit adapter maps a
  question to candidate experiments and likelihood models.
- M67 can supply cross-domain transfer candidates as additional unresolved
  records after receiving-domain validation.

No direct adapter is implied by this milestone. A question must be explicitly
selected and mapped to the downstream schema.

## Assurance limits

M68 does not authenticate source references, independently score novelty,
discover contradictions from raw corpora, execute experiments, estimate
causality, prove hypotheses, or promote claims in M57/M58. Caller-supplied
scores and evidence descriptions remain assumptions until independently
validated. A generated question is a research proposal, not a finding.
