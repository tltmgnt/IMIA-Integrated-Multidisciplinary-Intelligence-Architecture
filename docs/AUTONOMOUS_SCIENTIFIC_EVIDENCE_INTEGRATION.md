# IMIA Milestone 47 — Scientific Evidence Integration & Governed Claim Reconciliation Ω

## Objective
Unify claim records and evidence references across theory revision, prediction, observation, replication, anomaly diagnosis, reproduction, formal proof, and external sources. Require explicit human authorization for claim-status decisions.

## Capabilities
- Versioned scientific claim records and typed evidence artifacts.
- Content-digest and provenance-reference capture for each artifact.
- Many-to-one claim/evidence linking and deterministic evidence-snapshot digests.
- Review-cycle snapshot binding to prevent reviewers evaluating different evidence sets.
- Two distinct authorized reviewers required for reconciliation.
- Concordant decisions map to SUPPORTED, REJECTED, INCONCLUSIVE, or FURTHER_TESTING.
- Disagreement leaves the claim UNDER_REVIEW for escalation.
- Append-only SHA-256 hash-linked audit history.

## Lifecycle
PROPOSED → UNDER_REVIEW → (SUPPORTED | REJECTED | INCONCLUSIVE | FURTHER_TESTING). A new evidence cycle can be opened for claims in supported, inconclusive, or further-testing states. This implementation is an in-memory reference registry, not a production persistence or identity service.

## Governance and limitations
Reviewer authorization is a caller-configured allowlist, not connected to an identity provider. Artifact digests and provenance references are supplied values; artifact bytes are not fetched, authenticated, or validated. Review agreement is a governance gate, not proof of truth. The registry does not automatically infer claim support from evidence type, count, model score, or simulation result. External M41–M46 modules are represented by typed references and are not invoked as live services. No result should be described as a mathematical proof unless a separately validated proof artifact and proof-checking process establish that fact.

## Validation
20 focused tests are authored for registration, linking, review snapshot binding, authorization, distinct reviewers, disagreement handling, status transitions, and audit-chain integrity. Test authorship does not establish execution; inspect CI on the pull-request head.
