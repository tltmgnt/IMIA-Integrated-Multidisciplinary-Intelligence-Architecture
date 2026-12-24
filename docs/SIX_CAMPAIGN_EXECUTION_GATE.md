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


## External assurance-input bundle and CLI

The bounded six-campaign probe runner does not create independent reproductions, formal proofs or human reviews. Those artifacts must come from their actual execution and review processes. To avoid inventing them, the assurance intake accepts a separate JSON bundle exported from `CampaignEvidenceRegistry` and `IndependentReviewRegistry`.

Create the bundle with `build_assurance_input(...)`, then write it to a JSON file. Evaluate it with:

```bash
IMIA_REVIEW_SIGNING_KEY_HEX=<host-held-key-as-hex> \
  python -m imia.six_campaign_cycle_assurance \
  --input assurance-input.json \
  --out assurance-report.json
```

The execution and review signing keys are read separately from the environment and are never written into the bundle or report. The execution registry must attest both the primary run and the independent reproduction, binding each to its run/problem IDs, record digest, implementation, operator, environment and execution manifest. The review registry separately attests the independent review. If either key or registry is absent, the CLI emits a BLOCKED report and exits non-zero. Invalid signatures or unsupported schemas are rejected. A COMPLETE report means the six dossiers satisfy the declared evidence, reproduction, formal-outcome, adversarial and authenticated-review requirements; it does not mean the six mathematical problems are solved.


### Execution-attestation trust model

The host's `authorize_operator(operator_id, run_id, role)` callback must authenticate the operator and authorize the requested PRIMARY or REPRODUCTION role against a trusted identity source. The registry then signs the campaign-record digest, reproduction digest, execution-manifest digest and identity tuple. The reproduction attestation must use a different implementation, operator and environment from the primary execution. The review registry separately authenticates a reviewer who differs from the operator.

HMAC attestation proves that a record was issued by a holder of the host signing key and has not been altered relative to that key. It does not independently prove that a command actually ran, that the host callback is trustworthy, or that an environment is physically isolated. Protect the signing keys, audit the host authorization callback, and retain the underlying execution manifests and raw outputs. Never place signing keys in the assurance bundle, repository, or report.


### Safe-stop attestation

Each dossier also requires a signed SAFE_STOP attestation from the primary execution operator. The signed safe-stop manifest must assert that policy and resource limits were enforced and report a PAUSED, EXHAUSTED, STOPPED or CANCELLED session; zero active tasks; zero reserved budget; zero pending external actions; zero policy violations; a non-negative remaining budget; a stop reason; and digests for the scheduler, policy and resource-ledger snapshots. A missing or non-quiescent safe-stop record blocks cycle completion. This attestation records the host's observed stop state; the host must obtain those values from the actual scheduler and policy/resource ledgers rather than from caller-supplied claims.


### Policy and resource enforcement manifest

Both PRIMARY and REPRODUCTION execution manifests must attest that policy and resource limits were enforced. Each manifest binds a policy version, execution-plan digest, policy-decision-log digest, resource-limit digest, approval-decision-log digest, budget limit and spend, external-action count, and zero policy violations/unauthorized actions. The registry rejects a manifest that omits these fields, reports violations, or exceeds its budget. The signed digest binds the exact manifest supplied to the assurance intake. The host must populate these fields from the actual ResearchOS policy, approval and resource ledgers; caller-authored values alone are not proof of enforcement.
