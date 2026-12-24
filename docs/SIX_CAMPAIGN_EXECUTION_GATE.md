# IMIA Milestone — Six-Campaign Autonomous Research Execution Gate Ω

## Objective
Add a fail-closed completion gate for a new six-campaign research cycle. Six workspaces or six plans do not constitute six executed campaigns.

## Required inputs
- A CampaignEvidenceRegistry with records tagged to the exact cycle identifier.
- Exactly one campaign record for each stable problem ID.
- Non-empty computational output with a verified canonical digest.
- Linked evidence and an independent reproduction whose implementation, operator, and environment differ from the primary execution.
- An explicit formal-check outcome per run: PASSED, FAILED, or INCONCLUSIVE, with artifact and checker identifiers.
- Completed adversarial and independent reviews per run. The independent reviewer must differ from the campaign operator.

## Gate behavior
The evaluate_cycle API returns per-dossier validation, missing requirements, and COMPLETE or BLOCKED. Missing, duplicate, invalid, or evidence-free dossiers block completion. A formal-check outcome of PASSED, FAILED, or INCONCLUSIVE satisfies the explicit-outcome requirement when its artifact and checker metadata validate. FAILED and INCONCLUSIVE remain visible and set formal_check_passed=false; they do not make an otherwise complete research dossier structurally incomplete.

Cross-campaign synthesis is marked ready only when all six dossiers pass structural, provenance, reproduction and review validation. It may consume FAILED or INCONCLUSIVE formal outcomes as research evidence; it must preserve those outcomes and must never treat them as proof or success. Synthesis remains a separate operation consuming the validated evidence registry.

## Scientific and security boundaries
- This module does not execute experiments, Lean, external services, or reviewers.
- Reviewer identities, checker identifiers, and statuses are declarations; upstream provenance and authorization checks remain necessary.
- Digests establish content consistency, not authenticity or truth.
- Cycle completion is not a theorem proof, discovery, or Millennium Prize solution. solution_claim and theorem_verified remain false.
- Synthetic test fixtures are software test data, not scientific evidence.

## Acceptance criteria
1. Exactly one valid record for each of the six stable problem IDs.
2. Each record belongs to the requested cycle.
3. Missing, duplicate, invalid, or evidence-free dossiers block completion.
4. Output and independent reproduction digests validate and match.
5. Each dossier has an explicit formal-check outcome and identifiers.
6. Each dossier has completed adversarial and independent reviews.
7. Independent reviewer differs from campaign operator.
8. Failed and inconclusive outcomes remain visible.
9. Synthesis readiness requires all six dossiers to pass.
10. No automatic claim promotion, theorem verification, or solution claim.

## Validation
Focused tests cover complete and incomplete cycles, missing formal checks, failed outcomes, reviewer independence, cycle isolation, and non-certification safeguards. CI must be confirmed on the PR; authored tests alone do not establish a passing result.
