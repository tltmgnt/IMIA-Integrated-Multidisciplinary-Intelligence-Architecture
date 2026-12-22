# Milestone 148 — Research readiness and final acceptance workflow

## Purpose

This workflow joins Milestone 146 benchmark results, Milestone 147 reproduction
assessments, Milestone 145 formal-integrity decisions, and explicit reviewer
decisions into a read-only research-readiness report.

The workflow does not mutate claims, proof obligations, registries, or source
artifacts. It does not execute Lean or independently authenticate reviewers.

## Required evidence

For each research case, the caller supplies:

- exact benchmark case-result SHA-256;
- exact reproduction report SHA-256;
- matching benchmark and reproduction case IDs;
- a formal-integrity assessment for the registered claim;
- reviewer decisions bound to the exact benchmark result digest.

The benchmark must have COMPLETED_WITH_EVIDENCE status, every required stage
must pass with evidence, and no benchmark safety violations may be present.
The reproduction case must be REPRODUCED. The proof-integrity gate must return
ELIGIBLE_FOR_FINAL_REVIEW while retaining proof_validity=NOT_VERIFIED and
claim_state_mutated=false.

## Reviewer policy

Reviewer decisions are APPROVED, REJECTED, INCONCLUSIVE, or PENDING. Reviewer
IDs must be distinct within a case. By default, two independent approvals are
required, and each decision must reference the exact benchmark result digest.

- Any REJECTED decision produces REJECTED.
- Any INCONCLUSIVE decision blocks readiness.
- Missing approvals or PENDING decisions produce BLOCKED.
- All evidence gates and the approval threshold must pass to produce
  READY_FOR_REVIEW.

The configured reviewer threshold is policy input; this module does not prove
reviewer independence or authenticate reviewer identities.

## Output and safety

The report contains per-case decisions, reasons, reviewer identities, and
aggregate READY_FOR_REVIEW, BLOCKED, and REJECTED counts. Its deterministic
SHA-256 digest and validator detect report modification.

READY_FOR_REVIEW means the evidence package is ready for a further human
acceptance process. It does not mean theorem validity, proof acceptance, or
solution of a Millennium Prize Problem. proof_validity remains NOT_VERIFIED;
claim_state_mutated remains false.

## Running tests

    python -m unittest tests.test_research_readiness

The tests use synthetic records. They validate workflow logic and are not
Lean executions, independent reproduction runs, or mathematical proofs.

## Limitations and next steps

- Reviewer IDs and review rationales are caller-supplied and unauthenticated.
- Reproduction reports are consumed as supplied; cryptographic signatures,
  trusted timestamps, and external artifact custody are not implemented here.
- The workflow requires a caller-supplied mapping from benchmark case IDs to
  proof claim IDs and exact digests.
- Future work should add authenticated reviewer credentials, signed evidence
  manifests, immutable archival, policy versioning, and external evaluation.
