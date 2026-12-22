# IMIA Milestone 200 — Evidence-to-Theorem Equivalence and External Reviewer Authentication

## Objective

Close the structural gap left by Milestone 199: bind every external review to an exact mathematical statement and exact proof artifacts, and make the trusted identity/signature dependency explicit.

## Implemented

- Canonical, immutable evidence binding for each of the six open Millennium Problems: statement ID/version, candidate ID, theorem declaration, source, proof artifact, project, toolchain, environment, replay report, and prior dossier digests.
- Reviewer attestation schema: reviewer and organization identifiers, role, qualification evidence reference, exact scope, conflict declaration, validity interval, decision/findings, binding digest, nonce, key ID, trust-policy reference, and signature.
- Duplicate reviewer and nonce rejection; organization-diversity and minimum-reviewer checks.
- Pluggable trusted signature-verifier contract. A missing verifier or failed signature blocks acceptance.
- Exact digest binding checks and deterministic six-problem portfolio report.
- Immutable proof safeguards: `proof_validity=NOT_VERIFIED`, `theorem_resolution=NOT_ASSESSED`, and `claim_state_mutated=false`.

## Critical limits

This module does not supply a cryptographic trust root, verify real-world identity or qualifications, validate conflicts independently, or establish organizational independence. The injected verifier must be backed by a separately governed public-key and identity registry. A passing signature/binding gate establishes only that attestations are validly signed under that external trust policy and reference the exact recorded artifacts.

Most importantly, software digest equality cannot prove that a Lean declaration is semantically equivalent to the intended Millennium Problem statement. That requires qualified human mathematical review of the statement, formalization, definitions, assumptions, and proof obligations. The module deliberately reports `HUMAN_SEMANTIC_EQUIVALENCE_REVIEW_REQUIRED` and never marks a theorem proven.

## Tests

22 synthetic unit tests are included. They cover digest schema, canonical coverage/order, signature-verifier absence/failure, reviewer and nonce replay, organization diversity, rejection/inconclusive findings, report integrity, and proof-state invariants. Test execution and CI must be checked separately; inclusion is not a passing result.

## Six-problem dossier view

With no externally supplied signed attestation records, the conservative result is:

| Problem | Result | Remaining gate |
|---|---|---|
| Riemann Hypothesis | Blocked — no attestation input | Trusted signatures and human semantic review |
| P vs NP | Blocked — no attestation input | Trusted signatures and human semantic review |
| Navier–Stokes | Blocked — no attestation input | Trusted signatures and human semantic review |
| Yang–Mills | Blocked — no attestation input | Trusted signatures and human semantic review |
| Hodge Conjecture | Blocked — no attestation input | Trusted signatures and human semantic review |
| Birch–Swinnerton-Dyer | Blocked — no attestation input | Trusted signatures and human semantic review |

## Acceptance criteria

1. Exactly six canonical open-problem bindings are required.
2. Each binding includes all nine SHA-256 artifact references.
3. Each reviewer attestation is scope-bound to the exact binding digest.
4. Duplicate reviewer IDs and nonces are rejected.
5. At least two verified accepting reviewers from distinct organizations are required for a binding-consistency handoff.
6. A trusted verifier is mandatory for any positive reviewer-authentication assessment.
7. Human semantic equivalence review remains mandatory after cryptographic verification.
8. No proof-state promotion is permitted.

## Roadmap

- #199 — Final Independent Mathematical Audit (merged).
- #200 — Evidence-to-Theorem Equivalence and External Reviewer Authentication (this milestone).
- #201 — Independent Reproduction of Full Six-Problem Proof Packages.
- #202 — Cross-Reviewer Adversarial Proof Challenge and Disagreement Resolution.
- #203 — Final External Mathematical Certification Handoff.
