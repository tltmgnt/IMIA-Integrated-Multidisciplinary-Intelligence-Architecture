# End-to-End Millennium Research System Validation

## Purpose

Milestone 176 adds a deterministic validation harness for campaign-stage coverage, exact statement/source binding, adverse outcomes, and six-problem portfolio completeness. It assesses caller-supplied records; it is not an autonomous mathematical researcher or theorem prover.

## Canonical scope

The portfolio covers the six open Millennium Problems: Riemann Hypothesis, P versus NP, Navier–Stokes existence and smoothness, Yang–Mills existence and mass gap, Hodge Conjecture, and Birch and Swinnerton-Dyer. The solved Poincare Conjecture is excluded from open campaigns and may appear only as historical reproduction or a positive control.

## Pipeline stages

1. Statement ingestion
2. Structural decomposition
3. Hypothesis generation
4. Research execution
5. Counterexample analysis
6. Reproducibility
7. Formal verification
8. Independent review

Each immutable stage record is bound to campaign, problem, candidate, statement identifier/version/digest, and source digest. Missing, duplicate, stale, incomplete, adverse, or digest-invalid records block readiness. Evidence coverage and workflow completion are reported separately.

## Decisions

A campaign reaches READY_FOR_EXTERNAL_HUMAN_REVIEW only when every required stage has a complete, exact-bound record and an evidence digest. A portfolio reaches SIX_CAMPAIGN_WORKFLOW_VALIDATION_READY only when all six open problem campaigns reach that campaign-level decision.

These are workflow-validation decisions only. They do not imply that a formal proof is correct, that a Lean kernel actually executed, that a reviewer is independent or authenticated, or that a theorem is true.

## Trust boundary and limitations

- Stage records and evidence digests are caller supplied.
- Digests check integrity of supplied fields, not artifact availability, authenticity, provenance, or semantic correctness.
- The module does not launch agents, experiments, numerical solvers, Lean, proof checkers, or external reviewers.
- It does not inspect evidence bytes, authenticate identities, measure runner environments, or validate theorem-specific mathematical content.
- A FORMAL_VERIFICATION stage record is an input assertion, not proof that a trusted kernel ran. Independent review is likewise an input assertion.
- No claim state is changed.

All reports preserve proof_validity=NOT_VERIFIED, theorem_resolution=NOT_ASSESSED, and claim_state_mutated=false.

## Tests

Synthetic tests cover six-problem scope, complete and incomplete campaigns, missing and duplicate stages, statement/source staleness, adverse outcomes, digest validation, tampering, portfolio coverage, and Poincare positive-control restrictions.
