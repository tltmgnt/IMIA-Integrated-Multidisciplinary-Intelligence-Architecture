# External Proof Audit and Formal Acceptance Workflow

## Purpose

Milestone 165 adds a final external-audit layer after IMIA's integrated proof acceptance-readiness gate. It checks whether an external audit record is bound to the exact candidate, claim, and upstream acceptance report and records the audit disposition without changing theorem state.

## Workflow

1. The integrated proof acceptance gate checks formal integrity, kernel attestation, replay, environment, benchmark, and internal independent-review evidence.
2. Only cases marked `ELIGIBLE_FOR_EXTERNAL_FINAL_REVIEW` may advance to this external audit gate.
3. An external audit record identifies the candidate, claim, statement version/digests, upstream acceptance report, auditor, organization, audit scope, disposition, evidence digest, and auditor-attestation digest.
4. Missing, mismatched, inconclusive, or change-requested audits remain blocked. A rejection remains rejected.
5. An exact accepted audit produces `EXTERNAL_AUDIT_ACCEPTED_PENDING_FINAL_HUMAN_DECISION`.

## Audit record integrity

Records use canonical JSON SHA-256 digests. The report rejects duplicate audit IDs, duplicate case audits, unknown cases, tampered records, mismatched upstream report digests, and claim/candidate binding mismatches. The audit evidence and auditor attestation are referenced by digest and are not independently fetched or cryptographically authenticated here.

## Decision semantics

- `EXTERNAL_AUDIT_ACCEPTED_PENDING_FINAL_HUMAN_DECISION`: external audit acceptance is recorded; final mathematical judgment remains pending.
- `BLOCKED`: required audit is missing, inconclusive, requests changes, or has a binding problem.
- `REJECTED`: the external audit rejects the candidate or its proof evidence.

## Limitations and safety

- Auditor IDs and organizations are caller-supplied assertions. The attestation digest is a reference, not proof of identity or authority.
- This module does not inspect proof terms, independently run Lean, authenticate external infrastructure, verify audit evidence bytes, or establish mathematical truth.
- External audit acceptance is not theorem acceptance and does not establish a Millennium Problem solution.
- All reports preserve `proof_validity=NOT_VERIFIED`, `theorem_resolution=NOT_ASSESSED`, and `claim_state_mutated=false`.

Production deployment requires an independently governed auditor identity and key infrastructure, immutable evidence storage, external trust anchors, and a human mathematical review process.
