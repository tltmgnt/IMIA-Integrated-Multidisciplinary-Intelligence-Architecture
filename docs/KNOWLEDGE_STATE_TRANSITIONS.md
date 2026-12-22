# IMIA Milestone 19 — Autonomous Scientific Knowledge State Transition & Claim Dependency Engine Ω

## Purpose
Maintain a versioned graph of claims, hypotheses, evidence, and experiments; propagate evidence-change revalidation requirements to dependent claims; and preserve governed claim-state transitions and snapshots.

## Data model
- Node types: CLAIM, HYPOTHESIS, EVIDENCE, EXPERIMENT.
- Directed edge: prerequisite/source → dependent node. A path from changed evidence to a claim makes that claim downstream-affected.
- Claim states: PROPOSED, UNDER_REVIEW, SUPPORTED, REPRODUCED, VALIDATED, STALE, REJECTED.
- State events and snapshots are append-only in the local SQLite implementation.

## State transition policy
The engine enforces an explicit transition matrix. VALIDATED requires the current claim to be REPRODUCED and not stale, plus an injected governance callback returning an ACCEPTED receipt bound to the claim and target state. REJECTED also requires the callback. The callback is a deployment integration boundary, not an identity provider or cryptographic trust service.

## Evidence-change propagation
`record_evidence_change` requires a registered EVIDENCE node and a SHA-256 change digest. It traverses outgoing dependency edges and marks downstream claims STALE. It does not delete evidence, automatically reject claims, or claim that stale claims are false. A stale claim must return to UNDER_REVIEW before subsequent advancement.

## Audit and snapshots
State events form a SHA-256 hash chain. Snapshots capture sorted nodes, edges, and claim heads and are digest-verifiable. These controls are tamper-evident, not tamper-proof against privileged database replacement or coordinated rewrite.

## Validation
Eight unit tests cover cycle rejection, downstream invalidation, governance gating, stale-claim protection, snapshot/ledger verification, and invalid references/transitions. Tests are authored but must be run in the repository CI/runtime before being considered passed.

## Limitations
- SQLite is a local persistence implementation, not a distributed graph database.
- Governance callback security, reviewer identity, receipt signature validation, and authorization policy are deployment responsibilities.
- Node payloads are immutable on registration in this version; updates should be represented as new node IDs/versions in a future migration.
- Propagation only follows explicitly registered dependency edges.
- State labels are workflow metadata and do not establish scientific truth.
