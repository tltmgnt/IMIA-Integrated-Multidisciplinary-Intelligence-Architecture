# Portfolio-Scale Independent Proof Reproduction

## Purpose
Milestone 184 aggregates independent kernel replay evidence across every reachable proof obligation in a claim's Milestone 183 dependency closure. It requires multiple distinct replay runners and environments for each obligation before issuing a portfolio reproduction handoff.

## Inputs
- The complete obligation specifications used by the closure assessment.
- A digest-valid `ProofObligationClosureReport` for the target claim.
- An `IndependentReplayRegistry` containing records produced by the existing authenticated kernel replay workflow.
- An explicit mapping from every reachable obligation ID to its replay record IDs.
- A configurable minimum replay count (2–10; default 2).

## Assessment
For each reachable obligation, the evaluator:
1. validates the closure report and append-only replay registry;
2. requires an explicit replay assignment and rejects unassigned or reused records;
3. binds each replay to the exact obligation statement ID, version, and source digest;
4. requires the configured number of replay records;
5. requires each record to identify a distinct replay runner and environment;
6. counts confirmed, rejected, mismatched, and inconclusive outcomes;
7. blocks the obligation if any replay is not independently confirmed.

A portfolio is eligible for final proof review only when every reachable obligation has the required number of confirmed replays. Unreachable obligations are outside the selected claim closure and are not implicitly accepted.

## Decisions
- `PORTFOLIO_REPRODUCED_INDEPENDENTLY_REQUIRES_FINAL_PROOF_REVIEW`: all reachable obligations meet the multi-runner, multi-environment replay requirement.
- `PORTFOLIO_INDEPENDENT_REPRODUCTION_BLOCKED`: at least one obligation has too few replays or a rejected, mismatched, or inconclusive replay.

## Trust boundaries
This module consumes replay records; it does not launch Lean or independently inspect runner machines. The upstream replay module authenticates the original kernel attestation and checks the injected replay runner's declared identity/toolchain/digests. This portfolio layer enforces distinct declared runner and environment IDs, but it cannot prove organizational independence, prevent collusion, independently measure hardware or installed binaries, or authenticate the replay environment itself.

Matching replay results are evidence of reproducibility under the supplied trust model, not a mathematical proof of the target theorem. Statement semantics, source-to-proposition correspondence, imports, axioms, proof dependencies, and the completeness of the obligation graph still require independent audit.

All reports preserve `proof_validity=NOT_VERIFIED`, `theorem_resolution=NOT_ASSESSED`, and `claim_state_mutated=false`.

## Tests
Synthetic tests cover multi-runner/environment confirmation, insufficient replay count, duplicate runner/environment identities, exact statement/source mismatch, rejected/mismatched/inconclusive outcomes, missing or reused assignments, report tampering, and non-promotion safeguards.
