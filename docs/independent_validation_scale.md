# Independent Mathematical Validation at Scale

## Purpose
Milestone 178 aggregates independently authenticated mathematical-review and reproduction evidence for candidate discoveries evaluated in Milestone 177. It is a validation and reporting layer; it does not perform the reviews or rerun the experiments itself.

## Required evidence
Each case combines:
- A validated Milestone 177 discovery evaluation.
- An authenticated verification report from the existing HMAC trust-policy workflow.
- The expected benchmark-result and candidate-evidence SHA-256 digests.

The authenticated report must contain an exact candidate assessment matching candidate ID, statement ID/version, benchmark-result digest, and evidence digest. The existing authentication validator checks signed review/reproduction envelopes, trust-policy scopes, revocation, subject/organization consistency, and report integrity. This layer additionally requires at least two authenticated reviewers from two organizations and at least two reproduction runners and environments.

## Conservative decisions
- REJECTED and CHALLENGED reviews remain adverse.
- Insufficient independent review blocks.
- A review-ready candidate without reproduced results remains blocked.
- Unresolved issues prevent a clean pass.
- Only review-ready, reproduced cases with no unresolved issues receive INDEPENDENTLY_REVIEWED_AND_REPRODUCED.
- A portfolio passes only when every included candidate passes. Mixed portfolios remain in review.

## Exact-binding scope
The upstream independent review/reproduction report performs case-level statement/source/evidence binding checks. This aggregator rechecks candidate ID, statement ID/version, benchmark-result digest, and evidence digest against the supplied discovery evaluation and expected values. The upstream report's source and statement-text checks are relied upon through its validated report and authenticated signatures; this module does not independently inspect original artifacts.

## Limitations
- HMAC establishes possession of a configured shared secret, not real-world identity, institutional legitimacy, reviewer competence, or independence from collusion.
- The aggregator does not launch external reviewers or reproduction runners.
- It does not inspect artifact bytes, rerun computations, execute Lean, or prove theorem truth.
- An independently reviewed and reproduced result is evidence of review/reproducibility workflow completion, not proof acceptance.
- Outputs preserve proof_validity=NOT_VERIFIED, theorem_resolution=NOT_ASSESSED, and claim_state_mutated=false.

## Tests
Synthetic tests cover successful two-reviewer/two-organization and two-runner/two-environment case routing, rejected/challenged/insufficient reviews, missing reproduction, unresolved issues, exact statement/evidence mismatch, multi-candidate portfolios, duplicate candidates, digest tampering, and proof-state safeguards.
