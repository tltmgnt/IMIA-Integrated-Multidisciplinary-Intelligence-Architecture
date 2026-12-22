# Final Research Portfolio Evaluation

## Objective

Combine the existing six-problem final system evaluation, authenticated independent-validation portfolio, and one gap-closure benchmark per open Millennium problem into a single auditable portfolio decision.

## Inputs

- `MillenniumFinalEvaluationReport`: campaign, benchmark, proof-assurance, and independent reproduction readiness.
- `SixProblemIndependentValidationReport`: authenticated reviewer/organization and reproduction runner/environment assessment.
- Six `GapClosureBenchmarkReport` values: exact theorem-version-bound gap and evidence-ledger reconciliation.

Each input is validated with its existing upstream validator. This module additionally checks exact six-problem coverage, uniqueness, statement ID/version alignment, unresolved gaps, and unsupported closure claims.

## Decisions

A problem is `READY_FOR_FINAL_EXTERNAL_MATHEMATICAL_REVIEW` only when all upstream gates are ready, no unresolved gap remains, no unsupported closure claim exists, and the gap benchmark is bound to the same statement ID/version as independent validation.

The portfolio is `SIX_PROBLEM_PORTFOLIO_READY_FOR_FINAL_EXTERNAL_MATHEMATICAL_REVIEW` only when all six problems satisfy those conditions. Otherwise it requires further evidence.

## Proof boundary

This is the final workflow integration gate, not a theorem verifier. The gap benchmark's VERIFIED labels are evidence records and remain caller-declared at the underlying ledger boundary. The module does not independently inspect Lean source/proof bytes, execute a kernel, contact reviewers, establish reviewer competence, or prove a Millennium Problem.

All reports retain `proof_validity=NOT_VERIFIED`, `theorem_resolution=NOT_ASSESSED`, and `claim_state_mutated=false`. A separate expert mathematical proof review and independently trusted formal verification remain mandatory.
