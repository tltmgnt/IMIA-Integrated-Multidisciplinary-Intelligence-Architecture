# IMIA Milestone 204 — Cross-Reviewer Adversarial Proof Challenge

## Objective

Introduce a package-bound adversarial review gate that records counterexamples, reproduction disputes, assumption gaps, proof-step objections, dependency objections, and semantic mismatches. Independent adjudicators must resolve each challenge before the package can be handed to final external certification.

## Challenge lifecycle

1. A challenger submits a signed challenge bound to the exact problem and package SHA-256.
2. The challenge records a type, affected claim/proof-obligation identifier, description, and evidence references.
3. The trusted external signature verifier authenticates the challenge.
4. At least two verified adjudicators from distinct organizations independently assess it.
5. Matching adjudication decisions are recorded as UPHELD or DISMISSED. Conflicting or inconclusive decisions remain DISPUTED.
6. Only when all challenges are dismissed can the report permit handoff to final external certification. An upheld challenge requires remediation and a new review cycle.

## Fail-closed rules

- Reject wrong-problem or wrong-package challenges and adjudications.
- Reject duplicate challenge IDs, reviewer IDs, adjudication IDs, adjudicator IDs, and replayed nonces.
- Missing trust verifier, invalid signatures, insufficient adjudicators, or insufficient organization diversity keep the challenge unresolved.
- Reviewer disagreement is explicitly DISPUTED and blocks handoff.
- An UPHELD challenge blocks handoff; it is not silently converted into a proof rejection.
- A DISMISSED challenge requires documented findings/rationale.

## Trust boundary

The injected signature verifier must be backed by an external identity/key trust service. This module does not establish reviewer qualifications, independence beyond distinct organization identifiers, non-collusion, or mathematical correctness. A clean adversarial review only permits the package to proceed to final external certification; it does not certify the proof.

The invariant remains `proof_validity=NOT_VERIFIED`, `theorem_resolution=NOT_ASSESSED`, and `claim_state_mutated=false`.

## Synthetic tests

Twenty-five synthetic unit tests cover challenge types, package binding, signature failures, reviewer/adjudicator uniqueness, nonce replay, organization diversity, conflicting decisions, upheld/dismissed/inconclusive outcomes, report integrity, and proof-state invariants. They are authored but not claimed as executed or passing.
