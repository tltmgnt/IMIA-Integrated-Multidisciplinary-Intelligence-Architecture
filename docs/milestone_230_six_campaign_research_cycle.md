# IMIA Milestone 230 — Six-Campaign Research Cycle Orchestrator

## Objective

Create one auditable cycle record that coordinates all six Millennium Problem
campaigns from the approved resource-allocation portfolio. Every campaign is
represented on every cycle, including campaigns with no approved candidate.

## Campaign coverage

- Riemann Hypothesis (`riemann_hypothesis`)
- P vs NP (`p_vs_np`)
- Navier–Stokes (`navier_stokes`)
- Yang–Mills (`yang_mills`)
- Birch–Swinnerton-Dyer (`birch_swinnerton_dyer`)
- Hodge Conjecture (`hodge_conjecture`)

## Cycle stages

1. Allocation intake
2. Hypothesis and protocol review
3. Preregistration
4. Experiment execution
5. Evidence and counterexample review
6. Independent reproduction
7. Human adjudication
8. Verified learning feedback

The module currently records readiness and required next actions. It marks
allocation intake complete only for campaigns with an explicitly approved
candidate. It does not automatically advance later stages.

## Gates and outputs

- The source allocation portfolio must pass its integrity and invariant checks.
- Candidate IDs must exist in the source allocation and be approved proposals.
- A campaign without an approved candidate is marked `BLOCKED`, with a
  campaign-specific reason and remediation action.
- The result reports all six campaigns in canonical order and summarizes
  ready/blocked campaigns.
- SHA-256 digest protects the cycle record against accidental mutation.

## Important limits

This is a cycle orchestrator and readiness ledger, not an experiment runner.
It does not execute computations, reserve resources, authenticate external
evidence references, perform independent reproduction, or adjudicate results.
Those actions require separate authorized integrations and human review.
No proof or theorem status is inferred or changed:
`proof_validity=NOT_VERIFIED`, `theorem_resolution=NOT_ASSESSED`,
`claim_state_mutated=False`.

## Synthetic test coverage

Ten tests are authored for six-campaign coverage, approval gating, partial
readiness, stage tracking, non-execution guarantees, candidate linkage,
integrity tampering, proof-state invariants, and duplicate campaign detection.
Test execution status is not asserted by this pull request description.
