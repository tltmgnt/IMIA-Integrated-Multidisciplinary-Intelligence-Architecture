# IMIA M41 — Autonomous Scientific Knowledge Revalidation & Claim Dependency Invalidation Ω

## Purpose

M41 connects M40's human-adjudicated TECT-X `SUPPORTED` result to temporal evidence changes. It preserves accepted claim revisions and routes new evidence into controlled revalidation rather than silently overwriting conclusions.

## Workflow

1. Register a claim only from an M40 `SUPPORT` adjudication with an authorized `SUPPORTED` transition. Bind the claim to M40, M39 and M38 identifiers and SHA-256 digests.
2. Declare dependencies explicitly by claim ID. No graph proximity or inferred semantic relationship creates a dependency.
3. Record evidence events (`CONTRADICTS`, `INVALIDATES`, `EXPIRES`, `UPDATES`, `REAFFIRMS`) with provenance, source reference, digest, timestamp and verification status.
4. Unverified evidence is recorded and triggers a review-needed status; it does not invalidate or reject the claim.
5. Evidence marked `VERIFIED_BY_AUTHORITY` requires a reviewer identity and attestation, and opens `REVALIDATION_REQUIRED`. This remains an external attestation, not cryptographic source verification.
6. Propagate `DEPENDENCY_REVALIDATION_REQUIRED` only to explicitly declared downstream claims. This status is a review flag, not a falsity finding.
7. Resolve through two distinct reviewer attestations plus a separate authorized authority, all bound to the exact current claim digest. Choices: `REAFFIRM`, `SUPERSEDE`, or `WITHDRAW`. Each resolution creates a new immutable revision.

## State semantics

| Event | Claim status |
|---|---|
| Unverified evidence | `REVIEW_REQUIRED_UNVERIFIED_EVIDENCE` |
| Externally attested verified evidence | `REVALIDATION_REQUIRED` |
| Explicit upstream dependency affected | `DEPENDENCY_REVALIDATION_REQUIRED` |
| Authorized reaffirmation | `SUPPORTED` on a new revision |
| Authorized supersession | `SUPERSEDED` on a new revision |
| Authorized withdrawal | `WITHDRAWN` on a new revision |

No evidence event automatically sets a claim to `REJECTED`. Historical revisions are retained. A superseded claim's dependents remain flagged until separately reviewed.

## Persistence and integrity

Claim revisions and evidence/revalidation events are append-only SQLite records. Event records are SHA-256 hash chained; claim revisions are individually digested and chained per claim. These controls detect accidental or unauthorized row edits relative to the stored chain but are not tamper-proof against privileged database replacement. Claim-head status is a mutable projection of immutable history.

## Trust boundaries and limitations

- M40 adjudication identity, reviewer credentials and authorization are accepted as input records; this module does not re-authenticate them.
- Evidence bytes are not fetched or re-hashed. Source references, provenance and verification attestations are recorded, not independently authenticated.
- `VERIFIED_BY_AUTHORITY` is a caller-supplied status with a required attestation, not an internal verification service.
- The module does not determine causal relevance, scientific truth, or whether evidence logically refutes a proposition.
- Reaffirmation, supersession and withdrawal are governance decisions, not automated scientific conclusions.
- Dependency propagation follows only explicitly registered claim IDs; dependencies are not inferred from ontology or semantic similarity.

## Tests

Run:

```bash
pytest -q tests/test_autonomous_scientific_knowledge_revalidation.py
```

Tests are authored for validation and must run in the repository's supported CI environment before merge.
