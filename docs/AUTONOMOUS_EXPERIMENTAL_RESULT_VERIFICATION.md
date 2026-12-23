# IMIA M45 — Autonomous Experimental Result Verification, Replication & Theory Adjudication Ω

## Purpose
M45 adds digest-bound replication records and explicit human adjudication proposals to the M44 experiment/outcome workflow. It separates an original observation, an independent replication attempt, and a human-reviewed theory disposition.

## Workflow
1. Load the exact M44 experiment and outcome by ID. Validate their schemas and the outcome's binding to the experiment digest; optionally require the caller's expected outcome digest.
2. Register a replication with replicator identity, organization, protocol SHA-256, conditions, outcome, evidence references, deviations, execution reference, timestamp, and a self-attested independence declaration.
3. Compare outcomes by exact string equality only. Any original or replication deviations trigger review. Unverified or disputed evidence cannot silently become an agreement.
4. Assemble a proposal across all competing predictions recorded in the M44 experiment. Each observation is compared with each prediction's declared outcome set. A mismatch is a review flag, not automatic rejection.
5. Require two distinct reviewers and a separate authorized authority to affirm the same decision and exact proposal digest.

## Replication assessments
- `REPLICATION_AGREES` / `REPLICATION_DISAGREES`: exact string comparison, with no declared deviations and supplied VERIFIED labels.
- `REPLICATION_UNVERIFIED` / `REPLICATION_DISPUTED`: evidence status is insufficient or contested.
- `DEVIATION_REVIEW_REQUIRED`: one or more deviations were declared; agreement is not accepted as clean replication.

## Human adjudication decisions
`RETAIN_PENDING_MORE_EVIDENCE`, `SUPPORT_PREDICTIVE_COMPATIBILITY`, `REVISE_THEORY`, `SUSPEND_PENDING_REVIEW`, `REJECT_THEORY_CANDIDATE`.

These are recorded human decisions, not automatic model actions. Reviewers must be distinct, agree on the exact decision and proposal digest, disclose conflicts (or state `NONE_DECLARED`), and provide role, qualifications, rationale, timestamp, and attestation. A separate authority repeats the decision and digest.

## Persistence and limits
Replication, proposal, adjudication, and event records are append-only SQLite records with SHA-256 digests and a hash-chained event ledger. This detects local record alteration but does not authenticate external evidence, identities, organizations, independence, or attestations. Evidence verification labels are caller-supplied. The engine does not fetch evidence, execute experiments, determine scientific truth, infer causality, perform statistical analysis, or mutate M43 theory records, M41 claims, or TECT-X state. Predictive compatibility is not proof.

## API
- `register_replication(...)`
- `propose_theory_adjudication(...)`
- `adjudicate(...)`
- `get_replication(...)`, `get_proposal(...)`, `get_adjudication(...)`
- `verify_event_ledger()`

Run:
```bash
PYTHONPATH=src pytest -q tests/test_autonomous_experimental_result_verification.py
```
