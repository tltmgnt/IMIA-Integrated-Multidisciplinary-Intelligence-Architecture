# Milestone 36 — Autonomous Proof Evidence Consensus & TECT-X Acceptance Governance Ω

## Objective
Provide a deterministic evidence gate and explicit human-authorized TECT-X claim transition. The assessment is non-mutating; authorization returns a copied ProofRegistry with the selected claim state and a digest-bound approval record.

## Evidence gates
- Formal check belongs to the requested claim and passed.
- Traceability review is approved, asserts statement match, and refers to the same formal check.
- Axiom audit is complete and its policy status is AXIOMS_WITHIN_REVIEWED_ALLOWLIST.
- Every referenced independent reproduction is present and has INDEPENDENT_REPRODUCTION_MATCH status.
- Kernel consensus exists and has KERNEL_CONSENSUS_MATCH status.
- Freshness is explicitly CURRENT and the temporal queue is REVALIDATED or NOT_REQUIRED.
- Artifact/source digests agree across formal check, axiom audit, reproductions, and consensus.
- Freshness evidence digest is present and well-formed.

## TECT-X authorization
- Assessment emits deterministic SHA-256 digest and named blockers.
- Assessment does not mutate ProofRegistry.
- SUPPORTED or REPRODUCED requires all gates to pass and an explicit reviewer, timestamp, rationale, and approval ID.
- REJECTED, INCONCLUSIVE, and FURTHER_TESTING are explicit reviewer decisions; no automatic negative inference is made.
- Authorized transitions return a new ProofRegistry value and bind approval to the assessment digest.
- All selected evidence IDs are attached to the claim record.

## Important boundaries
- Evidence agreement is not proof of semantic equivalence or truth of a scientific claim.
- Authorization rebuilds the assessment from the current ProofRegistry before applying a transition, preventing callers from forging passing evidence-gate booleans.
- Reviewer identity is recorded but not cryptographically authenticated; organizational authorization must be enforced externally.
- Temporal freshness remains an externally supplied assertion with a digest-shaped evidence reference; deployments must validate that reference against a trusted Milestone 34 ledger before invoking authorization.
- Freshness is supplied by the caller from the temporal lifecycle ledger; this module does not query or schedule the queue itself.
- Kernel consensus inherits its source module's limits: environment identity and isolation are not independently proven by this acceptance gate.
- This is a deterministic governance implementation, not a claim that IMIA autonomously discovers or proves open mathematics.

## Tests authored
Nine test functions cover gate aggregation, stale evidence, missing traceability/axiom review, digest mismatch, reproduction/consensus disagreement, human authorization, evidence linking, tamper detection, and timestamp/decision validation. Execution and CI are reported separately.
