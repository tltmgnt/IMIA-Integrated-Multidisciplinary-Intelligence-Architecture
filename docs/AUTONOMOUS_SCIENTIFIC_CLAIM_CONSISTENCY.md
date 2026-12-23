# IMIA M42 — Autonomous Scientific Claim Consistency & Cross-Theory Conflict Resolution Ω

## Purpose

M42 accepts current M41 supported-claim records, records candidate conflicts, computes downstream review impact through explicit dependency IDs, and governs conflict adjudication. It does not infer contradiction from text similarity and does not automatically reject, modify, or withdraw claims.

## Pipeline

1. Register M41 claim records only when their current record status is `SUPPORTED`.
2. Submit a conflict candidate for two distinct claims, with an explicit conflict class, scope, rationale, submitter, timestamp, and evidence references.
3. Conflict classes: `DIRECT_CONTRADICTION`, `SCOPE_OVERLAP`, `CONDITIONAL_CONFLICT`, `QUANTITY_INCOMPATIBILITY`, `METHODOLOGICAL_DISAGREEMENT`, and `THEORY_LEVEL_INCOMPATIBILITY`.
4. Compute affected dependents by traversing only claim IDs explicitly declared in M41 dependency lists.
5. Adjudicate with at least two distinct reviewer attestations and a separate authorized authority. All must bind to the exact conflict digest and agree on the resolution.
6. Record one of `NO_CONFLICT`, `COEXIST_WITH_SCOPE`, `CONFIRM_CONFLICT`, or `ESCALATE_FOR_FORMAL_REVIEW`.
7. A confirmed conflict is marked `CONFIRMED_CONFLICT_REQUIRES_CLAIM_REVALIDATION`; claim revision and TECT-X state are not mutated. Use the M41 revalidation workflow to consider each affected claim separately.

## Status semantics

| Status | Meaning |
|---|---|
| `OPEN_FOR_REVIEW` | Conflict candidate recorded, not accepted as fact |
| `CLOSED_NO_CONFLICT` | Reviewers found no conflict within the reviewed scope |
| `CLOSED_SCOPED` | Claims can coexist under documented scope distinction |
| `CONFIRMED_CONFLICT_REQUIRES_CLAIM_REVALIDATION` | Conflict adjudicated; separate M41 review required |
| `ESCALATED` | Formal specialist review required |

## Audit and trust boundaries

Conflict candidates and adjudication events are append-only SQLite records. Event records are SHA-256 hash chained. Claim and conflict digests bind reviewer attestations to a precise snapshot. These controls are tamper-evident relative to stored records, not proof against privileged database replacement.

Evidence references are not fetched or cryptographically verified. Reviewer identity, qualifications, independence, and authority are external attestations. The system does not perform theorem proving, natural-language entailment, causal inference, or establish scientific truth. A conflict candidate is a structured assertion requiring review, not an autonomous discovery of logical inconsistency.

## Tests

Run `pytest -q tests/test_autonomous_scientific_claim_consistency.py`. Tests are authored for repository CI; merge only after CI execution and review.
