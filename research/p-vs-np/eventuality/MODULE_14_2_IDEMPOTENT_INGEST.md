# Module 14.2 — Idempotent CNF Event Ingestion

## Objective

Make retries of a CNF assessment safe when a caller cannot tell whether a previous append committed. The authoritative store remains `ResearchEventStore`; this module does not introduce another event store.

## Contract

- `persist_assessment(..., idempotency_key=None)` retains the existing behavior: each call is a distinct attempt.
- A supplied idempotency key must be a nonempty string no longer than 256 characters.
- The raw key is not persisted. Its SHA-256 digest is scoped to the ResearchEventStore session.
- The request fingerprint binds the assessment schema, status, original input digest, canonical digest, parse error, candidate list and source component.
- Repeating the same key with the same fingerprint returns the original retained event without appending.
- Reusing the key with different content fails closed.
- If two callers race, the loser re-reads the authoritative hash chain and returns the winner's event only when key and fingerprint match.
- A distinct key denotes a distinct attempt, even if the input bytes are identical.

## Trust and assurance boundary

Idempotency establishes retry identity and append behavior only. It does not establish source authenticity, correctness of classification, evidence resolution in CampaignEvidenceRegistry, independent reproduction, or TECT-X authorization. Candidate observations remain candidate-only; evidence promotion remains unauthorized.

## Required tests

- same-key retry returns the exact original event;
- same-key content mismatch does not append;
- distinct keys remain distinct attempts;
- malformed keys fail before writes;
- concurrent same-key calls converge on one event;
- the ResearchEventStore hash chain verifies after each case.

## Status

Implementation is proposed in PR #1042. Do not mark this module complete until exact-head CI and the concurrency regression test pass.
