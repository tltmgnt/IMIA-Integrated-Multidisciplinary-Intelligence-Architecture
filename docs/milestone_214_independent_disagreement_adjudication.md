# IMIA Milestone 214 — Independent Disagreement Adjudication

## Objective
Add a fail-closed, digest-bound workflow for independent review of disagreements identified by the Milestone 213 proof-artifact comparison engine.

## Delivered
- Immutable disagreement cases bind problem ID, left/right artifact-bundle SHA-256 digests, and the exact comparison-report digest.
- Reviewer credentials carry organization, role, scope, authority/key identifiers, qualification status, validity interval, and independence/conflict declaration references.
- Submissions bind the case, comparison report, both bundle digests, reviewer and organization, decision, rationale/evidence digest, timestamp, nonce, and signature.
- Mandatory injected trust callbacks validate signatures, case authorization, conflicts, cross-organization independence, and one-time nonce consumption.
- Two or more accepted reviewers and an affirmative external independence callback are required before consensus status is emitted.
- Mixed decisions remain DISPUTED; any INCONCLUSIVE decision remains INCONCLUSIVE. All accepted submissions and dissenting reviewer IDs are retained.
- Reports are content-addressed and tamper-checkable.

## Status semantics
- AWAITING_REVIEW: insufficient accepted independent review.
- CONSENSUS_UPHELD / CONSENSUS_DISMISSED: consistent independent reviewer decisions on the specific disagreement only.
- DISPUTED: accepted reviewers disagree.
- INCONCLUSIVE: at least one accepted reviewer cannot reach a conclusion.

No status establishes theorem validity, proof acceptance, semantic equivalence, or Millennium Problem resolution.

## Validation
15 synthetic unit tests are authored. They have not been executed in this change; CI status must be checked on the PR. The callbacks in tests are stubs, not production trust services.

## Boundaries and limitations
- No cryptographic implementation, trust root, reviewer identity proofing, credential registry, durable nonce service, institutional independence database, or external evidence store is included.
- Credential qualification and the credential validity interval at the signed submission timestamp are structurally checked; actual credential authority, revocation, and current-time validity require trusted deployment callbacks/services.
- The independence callback must assess more than different organization labels; the module does not infer independence from names.
- Callback correctness and atomic nonce-consumption semantics are external responsibilities. The nonce callback receives `(authority_id, nonce)` and can be wired to Milestone 209 `SQLiteNonceStore.consume`.
- Adjudication records a review outcome only. It never promotes proof state.

## Files
- `src/imia/independent_disagreement_adjudication_214.py`
- `tests/test_independent_disagreement_adjudication_214.py`
- `docs/milestone_214_independent_disagreement_adjudication.md`
