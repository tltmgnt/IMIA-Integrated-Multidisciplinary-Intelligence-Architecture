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
The evaluate_cycle API returns per-dossier validation, missing requirements, and COMPLETE or BLOCKED. Missing, duplicate, invalid, or evidence-free dossiers block completion. Formal failures and inconclusive outcomes are preserved transparently; the gate requires an explicit outcome, not universal success.

Cross-campaign synthesis is marked ready only when all six dossiers pass. Synthesis remains a separate operation consuming the validated evidence registry.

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


## Authenticated-review CLI mode

The Python gate API and `cycle_assurance.py` CLI support a strict authenticated-review profile. The CLI accepts:
- `--review-registry`: a signed `IndependentReviewRegistry.snapshot()` JSON file.
- `--review-attestation-ids`: a JSON object mapping each campaign run ID to its attestation ID.
- Authenticated review is required by default. `--require-authenticated-reviews` makes the default explicit; `--allow-legacy-declared-reviews` is a compatibility-only opt-out and must not be used to satisfy the autonomous-research acceptance gate.
- `IMIA_REVIEW_SIGNING_KEY_HEX`: the host-managed signing key, supplied through the process environment and never written into the registry file.

The registry snapshot loader verifies each HMAC signature, the hash-chained event audit, and correspondence between attestation records and audit events before the cycle gate evaluates dossier bindings. Snapshot restoration disables new attestation issuance; only verification is permitted.

Example:

```bash
export IMIA_REVIEW_SIGNING_KEY_HEX="<host-managed-64-or-more-hex-characters>"
python -m imia.cycle_assurance \
  --cycle-id "$CYCLE_ID" \
  --registry registry.json \
  --formal-checks formal-checks.json \
  --adversarial-reviews adversarial-reviews.json \
  --independent-reviews independent-reviews.json \
  --review-registry review-registry.json \
  --review-attestation-ids review-attestation-ids.json \
  --require-authenticated-reviews \
  --output assurance.json
```

By default, the CLI rejects missing review registries or attestations. Only an explicit `--allow-legacy-declared-reviews` flag enables declaration-based compatibility; that mode must not be represented as authenticated independent review. The strict profile still relies on the host's identity authorization and signing-key custody; HMAC is not a public-key non-repudiation scheme.
