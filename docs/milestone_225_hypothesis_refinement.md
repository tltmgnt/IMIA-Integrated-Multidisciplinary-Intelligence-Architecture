# IMIA Milestone 225 — Counterexample-Driven Hypothesis Refinement

## Objective
Turn challenge findings into explicit, human-authored revisions without erasing the original hypothesis or its adverse evidence.

## Workflow
1. Bind a refinement portfolio to the exact Milestone 221 discovery digest and Milestone 224 challenge digest.
2. Require a researcher submission for counterexample, assumption-failure, inconclusive, or blocked outcomes.
3. Preserve every counterexample and failed-assumption reference.
4. Record revised statement, scope, assumptions, rationale, and next discriminating test.
5. Route revised candidates to a fresh independent challenge; do not mark them validated or proven.

## Decisions
- `REVISE`: record a human-authored revised candidate, pending re-challenge.
- `RETEST`: record a proposed discriminating test; execution remains outstanding.
- `WITHDRAW`: withdraw the candidate with rationale while preserving history.
- `DEFER`: defer further work without implying success.

## Blockers
A counterexample cannot be silently dropped. Assumption-failure references must be explicitly addressed. A blocked upstream challenge cannot proceed to retest until its upstream blocker is cleared. Missing refinements remain visible.

## Trust boundaries
This engine does not generate mathematical revisions autonomously, decide whether a counterexample is valid, execute tests, authenticate reviewer identities, or establish novelty. Researcher and evidence references are caller-supplied identifiers.

## Proof-state invariant
Refinement is a research-management operation only: `proof_validity=NOT_VERIFIED`, `theorem_resolution=NOT_ASSESSED`, and `claim_state_mutated=false`.

## Tests
Eleven synthetic tests are authored for counterexample retention, assumption handling, missing refinements, duplicate/unknown submissions, blocked retest, withdrawal, evidence requirements, proof-state isolation, and digest integrity. Execution is not claimed.
