# IMIA Milestone 20 — Autonomous Cross-Claim Consistency, Contradiction Detection & Scientific Reconciliation Engine Ω

## Purpose
Compare structured scientific claims across research campaigns, identify explicit contradictions and incompatible assumptions, and preserve reconciliation work as auditable reports.

## Structured input contract
Each claim includes a unique claim_id, campaign_id, proposition_key, polarity (AFFIRMS or NEGATES), value, scope, assumptions, evidence references, and optionally exclusive_values. Proposition keys must be normalized by the upstream research workflow. Scope equality is required unless one scope is explicitly unspecified, in which case overlap is treated as possible.

## Detection
- DIRECT_CONTRADICTION: opposing polarities for the same proposition key, or values explicitly declared mutually exclusive.
- ASSUMPTION_CONFLICT: shared assumption key with different declared values.
- POTENTIAL_VALUE_CONFLICT: differing values without an explicit mutual-exclusion declaration.
- DUPLICATE_OR_CORROBORATING_CLAIM: same proposition, polarity, and value. This is not proof of independent corroboration.

## Reconciliation
Findings include competing claim IDs, campaign IDs, evidence references, and a discriminating-question prompt with fields needed for a preregistered experiment design. The engine does not execute experiments, adjudicate scientific truth, or change claim states.

## Audit
Reports are stored in append-only SQLite and linked by a SHA-256 hash chain. The chain is tamper-evident, not tamper-proof against privileged database replacement or rewrite.

## Validation
Eight tests cover polarity contradictions, duplicate claims, explicit exclusivity, assumption conflicts, scope separation, reconciliation boundaries, input validation, and ledger verification. Tests are authored and require CI/runtime execution before being considered passed.

## Limitations
- Deterministic structured comparison only; no natural-language entailment, ontology alignment, unit conversion, or causal reasoning.
- Proposition-key normalization and scope semantics are upstream responsibilities.
- Different evidence IDs do not imply independent experiments or replication.
- The proposed discriminating question is not an executable protocol.
