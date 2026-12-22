# Milestone 198 — Six-Problem Final Certification Review and Closure

## Objective
Assemble one deterministic, digest-addressed dossier for each of the six open Millennium Prize Problems. The aggregator consumes the final research portfolio (#195), external proof-package summary (#196), and independent Lean replay report (#197).

## Canonical dossier set
1. Riemann Hypothesis — `riemann-hypothesis`
2. P versus NP — `p-vs-np`
3. Navier–Stokes Existence and Smoothness — `navier-stokes`
4. Yang–Mills Existence and Mass Gap — `yang-mills`
5. Hodge Conjecture — `hodge-conjecture`
6. Birch and Swinnerton-Dyer — `birch-swinnerton-dyer`

Poincaré is excluded because it is solved and may only serve as a historical positive control.

## Per-dossier result
Each result includes the upstream portfolio decision, package decision and digest, replay decision and digest, declared reviewer/organization/replay/runner/environment counts, authenticated and successful replay counts, blockers, and a deterministic dossier digest.

## Conservative states
- `DOSSIER_COMPLETE_REQUIRES_EXTERNAL_REVIEW`: dossier inputs are present and meet the declared structural gates; external authentication and human certification remain mandatory.
- `BLOCKED_OR_INCOMPLETE`: one or more upstream gates or replay checks failed.

Portfolio completion is `SIX_PROBLEM_DOSSIERS_ASSEMBLED_REQUIRES_EXTERNAL_AUTHENTICATION_AND_HUMAN_CERTIFICATION`. It is not a proof or certification decision.

## Trust boundary
The #196 aggregate explicitly describes its packages as unauthenticated and does not expose per-package statement/source/artifact digests. Therefore this integration deliberately records `EXTERNAL_REVIEWER_IDENTITY_AND_PACKAGE_ARTIFACT_EQUIVALENCE_REQUIRE_EXTERNAL_AUDIT` as a blocker in every dossier, even when upstream inputs are otherwise complete. The #197 HMAC receipt proves possession of a configured shared key, not real-world identity, expertise, non-collusion, or organizational independence. Lean process success and an axiom listing do not establish equivalence to the intended Millennium statement.

## Proof-state invariants
All reports preserve:
- `proof_validity = NOT_VERIFIED`
- `theorem_resolution = NOT_ASSESSED`
- `claim_state_mutated = false`

## Validation
Synthetic contract tests cover the canonical six-problem registry, Poincaré exclusion, conservative state vocabulary, external-review requirements, digest shape, and per-problem identity. These are synthetic tests, not actual dossier evidence or mathematical verification.
