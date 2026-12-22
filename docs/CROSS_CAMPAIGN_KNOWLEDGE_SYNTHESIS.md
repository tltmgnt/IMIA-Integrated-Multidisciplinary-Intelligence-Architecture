# IMIA Milestone 27 — Autonomous Cross-Campaign Knowledge Synthesis Ω

## Purpose
Synthesize structured observations across research campaigns while preserving provenance and keeping descriptive comparison separate from scientific adjudication.

## API
`CrossCampaignKnowledgeSynthesizer(path=":memory:")`
`synthesize(synthesis_id=..., observations=[...], unresolved_gaps=[...], minimum_independent_sources=2, now=None)`

Each observation requires `claim_id`, `campaign_id`, `proposition_key`, `polarity` (AFFIRMS/NEGATES), `discipline`, and `independence_key`. Optional fields: `value`, `scope`, `evidence_refs`, `concept_tags`, `observation_type`. Independence keys must represent the cohort/source unit the caller considers independent; separate campaigns alone do not count.

## Outputs
- Proposition-group status: CROSS_SOURCE_AGREEMENT, AGREEMENT_INSUFFICIENT_INDEPENDENCE, CONTRADICTORY_OBSERVATIONS, or MIXED_OR_UNRESOLVED.
- Replication/reconciliation recommendations for conflicts or insufficient independence.
- Cross-disciplinary shared-tag connections with hypothesis prompts, not accepted hypotheses.
- Candidate gap feedback for human portfolio review.
- Evidence provenance pointers and an append-only SHA-256 report ledger.

## Governance boundary
This module does not call the portfolio optimizer, run experiments, register evidence, update hypotheses, authenticate source material, or change claim states. It does not infer natural-language semantics, normalize units, estimate statistical effects, or adjudicate truth. The ledger is tamper-evident, not tamper-proof; source and independence metadata are caller-supplied.

## Tests
Nine unit tests are provided. Execution and CI status must be confirmed independently in the target environment.
