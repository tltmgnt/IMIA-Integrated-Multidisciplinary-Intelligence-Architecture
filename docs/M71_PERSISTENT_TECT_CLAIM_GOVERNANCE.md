# M71 — Persistent TECT Claim Governance Ω

## Purpose

M71 connects the M55 reproduction record gate, M56 review gate, M57 claim lifecycle, M58 append-only persistent registry, and M59 provenance graph. It adds a separate TECT decision stream and never equates a generated result with an accepted claim.

## Lifecycle

1. Register a claim against a canonical manifest and previously registered dependencies.
2. Submit reproduction runs and an independent review record through M58, which replays M55/M56/M57 rules.
3. Only a \`REVIEWED_CANDIDATE\` can pass the TECT authorization gate.
4. TECT decisions require an authorization decision, review ID, evidence references, independent-review assertion, counterexample consideration, and declared scope.
5. A passing decision is recorded as \`ACCEPTED_WITHIN_SCOPE\`; missing requirements are \`BLOCKED\`.
6. Rejections retain a reason and reviewer reference. Revocations propagate through the M58 dependency lifecycle.

## API

\`PersistentTECTClaimGovernance(database_path)\`

- \`register_claim(claim_id, manifest, dependencies=())\`
- \`submit_reproduction(claim_id, manifest, runs, review, provenance_refs=())\`
- \`authorize(claim_id, tect_assurance)\`
- \`reject(claim_id, reason, reviewer_ref)\`
- \`revoke(identifier, reason)\`
- \`status(claim_id)\`, \`history(claim_id)\`, \`verify()\`, \`close()\`

The M58 lifecycle remains the authoritative reproduction/dependency status. M71's separate append-only event stream records scoped TECT decisions and rejection/revocation rationale. M59 stores claim, reproduction artifact, and decision provenance nodes.

## Assurance boundaries

The M55 Run records and M56 Review records are caller-supplied. Reviewer/operator/verifier identity is not authenticated by these modules. TECT fields are also caller-supplied assertions, not signatures or proof of independence. The hash chain detects inconsistent history but is not a defense against an actor who can rewrite the database and recompute every hash.

\`ACCEPTED_WITHIN_SCOPE\` means only that the declared software gates passed for the stated scope. It is not a theorem, causal proof, universal generalization, or certification of external facts. Reproduction evidence must remain inspectable, and revocation can supersede prior scoped acceptance.

## Validation

Eight regression tests cover reproduction review, TECT gating, fail-closed behavior, rejection rationale, dependency revocation, restart persistence, invalid input, and manifest mismatch. Tests are added but must be run in repository CI before merge.
