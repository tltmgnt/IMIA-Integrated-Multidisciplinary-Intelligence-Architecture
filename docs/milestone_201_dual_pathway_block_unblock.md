# Milestone 201 — Dual-Pathway BLOCK / UNBLOCK Control Engine

## Objective

Implement two connected but logically separate controls for the six open Millennium Problem dossiers.

- BLOCK is fail-closed: missing, false, or unassessed requirements remain blockers.
- UNBLOCK creates a remediation path and resolves a blocker only when exact, gate-specific evidence is authenticated by an injected external verifier and independently attested by at least two distinct organizations.

## Eight gates

| Gate | Acceptance criterion | Remediation |
|---|---|---|
| B1 Statement | Exact intended statement, version, digest | Register and independently verify statement identity |
| B2 Formalization | Human-reviewed semantic equivalence | Obtain qualified mathematical review |
| B3 Artifacts | Exact source, proof, project, dependency, toolchain integrity | Supply and verify the complete artifact package |
| B4 Kernel | Authenticated intended Lean kernel execution | Supply authenticated execution receipt |
| B5 Reproduction | Independent reproduction in separate environments | Obtain independent runner records |
| B6 Review | Authenticated independent qualified reviewers | Obtain externally trusted signed attestations |
| B7 Mathematics | Documented mathematical correctness assessment | Obtain expert mathematical assessment |
| B8 Certification | Final external certification decision | Complete external certification process |

## Implementation

The module provides:

- evaluate_block_gate: evaluates all eight gates for one canonical open problem.
- assess_unblock: validates exact gate and acceptance-criteria binding, artifact SHA-256, evidence uniqueness, nonce replay protection, injected signature verification, and distinct verified organizations.
- evaluate_six_problem_block_control: creates an ordered six-problem portfolio snapshot; missing problem inputs are blocked.
- validate_six_problem_block_control: verifies coverage, count reconciliation, report digest, and proof-state invariants.

## Trust boundary

The signature verifier is an injected dependency. No trust root, public-key registry, identity service, qualification registry, Lean runner, or external certification authority is implemented here. A signature accepted by a configured verifier is only as trustworthy as that verifier and its policy. The artifact digest proves byte identity, not artifact correctness.

An all-green BLOCK assessment means eligible for final external review, not certified. An UNBLOCK completion means remediation requirements were met, not that a theorem has been proven.

All reports preserve proof_validity=NOT_VERIFIED, theorem_resolution=NOT_ASSESSED, and claim_state_mutated=false.

## Tests

Twenty-five synthetic tests cover fail-closed gates, invalid inputs, exact criteria matching, signature-verifier absence/failure, organization diversity, cross-problem evidence, duplicate IDs/nonces, digest validation, six-problem aggregation, report integrity, and proof-state invariants. Tests are authored but are not claimed as executed or passing.
