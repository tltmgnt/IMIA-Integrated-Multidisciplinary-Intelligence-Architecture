# Millennium Research System Final Evaluation — Milestone 185

## Purpose
This module produces one evidence-aware final evaluation across the six currently open Millennium Prize Problems. It integrates existing campaign workflow validation, the canonical six-problem benchmark, end-to-end proof-assurance handoff, and Milestone 184 independent reproduction portfolios.

The solved Poincaré Conjecture is excluded from the active six-problem portfolio. It remains suitable only as a historical reproduction or pipeline positive control under the existing adapter policy.

## Required inputs
- A digest-valid campaign portfolio.
- A digest-valid Millennium benchmark report covering the canonical six open problems.
- A digest-valid proof-assurance report.
- Exactly one explicit `ProblemFinalEvidence` binding for each open problem, linking problem, claim, candidate, and its independent reproduction portfolio.

## Per-problem integration checks
For each problem, the evaluator:
1. requires a campaign report and the campaign's workflow-ready decision;
2. matches the benchmark result to the exact campaign ID;
3. records track coverage, proof-obligation coverage, evidence support/contradiction/inconclusive rates, reproducibility, independent review, and Lean outcome rates;
4. requires complete research-track coverage and no benchmark blockers;
5. matches the claim and candidate to the proof-assurance case and requires the final human-decision handoff;
6. validates the reproduction portfolio for that claim and requires every reachable obligation to have the required independent replay evidence;
7. preserves all blockers and produces a digest-bound per-problem assessment.

## Portfolio decisions
- `SIX_PROBLEM_PORTFOLIO_ELIGIBLE_FOR_FINAL_HUMAN_REVIEW`: all six problem assessments meet the workflow, benchmark, assurance, and reproduction gates.
- `SIX_PROBLEM_PORTFOLIO_REQUIRES_FURTHER_EVIDENCE`: one or more problems are missing evidence or remain blocked.

Eligibility is only a handoff for final human mathematical review. It is not a claim that an external auditor has established theorem truth, and it is not a proof certificate.

## What this module does not do
- It does not generate mathematical conjectures or proof terms.
- It does not launch agents, experiments, or Lean.
- It does not independently inspect evidence artifact bytes or validate semantic equivalence of a formal statement to the intended Millennium problem.
- It does not prove runner/organization independence beyond the upstream declared/authenticated evidence model.
- It does not decide whether a proof is mathematically complete, whether assumptions are acceptable, or whether a theorem is solved.

All final reports preserve:
- `proof_validity=NOT_VERIFIED`
- `theorem_resolution=NOT_ASSESSED`
- `claim_state_mutated=false`

## Interpretation
The output is an auditable inventory of workflow completion, evidence coverage, independent reproduction status, and unresolved blockers across the six open problems. It is designed to make unsupported claims harder, not to infer progress toward a solution from benchmark scores or Lean acceptance counts.
