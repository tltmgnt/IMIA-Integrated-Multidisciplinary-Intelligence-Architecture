# Six-Problem Independent Mathematical Validation

## Purpose

Aggregate authenticated independent review and reproduction reports for the six open Millennium Prize problem campaigns. This is a portfolio validation gate, not a theorem prover.

## Inputs

Each `ProblemValidationInput` binds one canonical open problem to a statement ID/version, candidate ID, evidence SHA-256, and an `AuthenticatedVerificationReport` emitted by the existing trust-policy assessment.

The existing authenticated boundary verifies HMAC signatures against configured principals and scopes, then runs exact-binding review/reproduction assessment. HMAC establishes possession of configured secrets; it does not establish real-world identity, institutional affiliation, competence, independence from collusion, or mathematical truth.

## Acceptance requirements

- Exactly the six canonical OPEN adapters; Poincaré is excluded.
- One unique report per problem and no cross-problem evidence-digest reuse.
- At least two authenticated reviewers from at least two organizations.
- At least two authenticated reproduction runners and environments.
- Every case must match the requested statement ID/version, candidate ID, and evidence digest.
- Every case must be REVIEW_READY and REPRODUCED with no unresolved issues.
- Challenges, rejections, inconclusive runs, and insufficient coverage block acceptance.

Reviewer identity overlap across different problem areas is reported, not automatically rejected: a reviewer may legitimately assess more than one problem. Disagreement within a case is blocking.

## Outputs

Deterministic per-problem and portfolio digests, reviewer/organization/runner/environment coverage, case counts, identity-overlap count, and a final-review handoff decision.

Positive decision: `SIX_PROBLEM_INDEPENDENT_VALIDATION_CONFIRMED_REQUIRES_FINAL_PROOF_REVIEW`.

## Safety boundary and limitations

The module consumes authenticated reports; it does not itself contact reviewers, launch independent Lean runs, inspect proof artifact bytes, establish reviewer competence, prove organizational independence, or verify the theorem. The upstream report schema does not expose every signed source field in the aggregate assessment; exact statement/candidate/evidence fields are checked here, while source and statement-text verification remain the upstream authenticated assessor's responsibility.

The result always retains `proof_validity=NOT_VERIFIED`, `theorem_resolution=NOT_ASSESSED`, and `claim_state_mutated=false`. Human mathematical proof review remains mandatory.
