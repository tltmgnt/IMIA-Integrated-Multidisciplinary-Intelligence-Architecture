# Milestone 153 — Independent Mathematical Review and Reproduction

## Purpose

Connect independent review and reproduction observations to the exact statement-bound cases in the Milestone 152 problem benchmark corpus. The module is a read-only evidence assessment layer. It does not establish theorem truth or promote proof state.

## Data flow

1. Validate the registered statement corpus and its source/text digests.
2. Recompute the supplied benchmark corpus evaluation and require exact equality with the caller-supplied evaluation.
3. Bind one candidate per case to the exact benchmark case-result digest, formal-source digest, and candidate evidence digest.
4. Accept reviewer records only when they match the case's statement ID/version, statement/source digests, candidate ID, benchmark result digest, and evidence digest.
5. Accept reproduction attestations only when the same bindings match and the reproduction environment fingerprint identifies the candidate's formal source digest.
6. Assess reproduction outcomes using the existing Milestone 147 audit, retaining its requirement for distinct environments and runners and exact fingerprint/result/evidence agreement.
7. Produce deterministic, digest-protected, per-case and aggregate assessments.

## Review outcomes

- `REVIEW_READY`: configured minimum of distinct supporting reviewer IDs and organizations, with no matching challenge, inconclusive, or reject.
- `CHALLENGED`: at least one matching challenge.
- `INCONCLUSIVE`: at least one matching inconclusive decision.
- `REJECTED`: at least one matching reject decision.
- `INSUFFICIENT_INDEPENDENT_REVIEW`: support threshold not met.

Review decisions are preserved rather than averaged away. Stale or mismatched reviews are excluded and recorded as unresolved issues. Duplicate review IDs or reviewer IDs are rejected.

## Reproduction outcomes

The module delegates exact run comparison to `reproduction_audit.audit_reproductions`. A reproduction run must bind to the exact case, statement version, candidate, benchmark result, evidence digest, and formal-source fingerprint. A matching run also needs a distinct environment ID and runner ID from the baseline.

The existing reproduction audit distinguishes `REPRODUCED`, `NON_REPRODUCIBLE`, `ENVIRONMENT_DEPENDENT`, `INSUFFICIENT_INDEPENDENT_RUNS`, and `INSUFFICIENT_MATCHING_REPRODUCTIONS`. The new layer preserves those distinctions.

## Safety and interpretation

- Every report and case assessment retains `proof_validity=NOT_VERIFIED`.
- `claim_state_mutated=false`; no proof registry or statement state is modified.
- `BENCHMARK_COMPLETE_FOR_REVIEW`, `REVIEW_READY`, and `REPRODUCED` are evidence workflow statuses, not mathematical proof acceptance.
- Reviewer IDs, organizations, runner IDs, and environment IDs are caller-supplied. Distinct labels do not cryptographically establish identity, qualification, institutional independence, or execution isolation.
- Reproduction runs are supplied observations. This module does not provision environments, execute Lean, run tests, or independently verify the underlying mathematics.
- The Poincaré Conjecture remains a historical solved positive-control adapter; it is not represented as an open Millennium problem.

## API

- `CandidateCaseBinding`
- `create_independent_case_review`
- `create_case_reproduction_attestation`
- `assess_independent_reviews_and_reproduction`
- `validate_independent_review_reproduction_report`

The test suite uses synthetic statements, synthetic reviewer records, and synthetic reproduction fingerprints. Synthetic test success would validate software behavior only, not any Millennium Problem claim.
