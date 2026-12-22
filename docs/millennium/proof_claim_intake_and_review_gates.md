# Millennium Proof-Claim Intake and Review Gates

**Snapshot date:** 21 December 2026  
**Module:** `imia.millennium_claim_intake`

## Purpose

This module creates evidence-first intake records for public claims concerning the Riemann Hypothesis, Navier–Stokes, and the Birch–Swinnerton-Dyer conjecture. It does not certify any proof. It separates an announcement from artifact ingestion, independent mathematical review, computational reproduction, and Clay prize acceptance.

## Current intake seeds

| Track | Announcement source | Intake state | Scope issue to test |
|---|---|---|---|
| Riemann Hypothesis | [Clay update, 4 Dec 2026](https://www.claymath.org/news/millennium-prize-problems-update/) | Artifact not ingested; review not started | Obtain exact manuscript, Lean project revision, theorem statement, dependency closure |
| Navier–Stokes | [OpenAI research post, 8 Sep 2026](https://openai.com/index/navier-stokes-solution/) | Artifact not ingested; review not started | Compare exact hypotheses, forcing, initial data, quantifiers, and official cases C/D |
| Birch–Swinnerton-Dyer | [OpenAI preprint repository, 19 Dec 2026](https://github.com/openai/math/tree/main/preprints/On-the-Birch-and-Swinnerton-Dyer-Conjecture-for-elliptic-curves-over-Q-December-19-2026) | Artifact links located but not ingested; review not started | Rank equality over Q versus the full leading-term formula in the Clay statement |

The BSD repository README says the rank equality leaves the leading coefficient undetermined in general. Therefore the intake explicitly distinguishes the rank result from the full leading-term formula. This is a scope-review requirement, not a verdict on the proof's correctness.

## Required review sequence

1. **Source capture:** preserve the exact announcement and official problem statement.
2. **Artifact ingestion:** download the manuscript and formalization; record immutable commit/version, file inventory, and SHA-256.
3. **Statement mapping:** compare the paper and Lean theorem against the official Clay formulation, including domains, hypotheses, quantifiers, boundary/initial conditions, and all cases.
4. **Dependency audit:** enumerate imported theorems, axioms, custom structures, admitted assumptions, external libraries, and proof dependencies.
5. **Independent mathematical review:** attach named reviewer reports and classify objections; do not infer acceptance from a compiler pass.
6. **Reproduction:** rerun the exact formal project in a pinned environment and record toolchain, dependencies, command, logs, and result.
7. **Governance:** keep Clay acceptance separate from technical review. No automatic state transition declares a problem solved.

## Data model and API

`list_claim_intakes()` and `get_claim_intake(claim_id)` return defensive copies. `record_artifact` requires a known revision and SHA-256. `record_review` and `record_reproduction` require report provenance. `validate_claim_intake` rejects any attempt to set `solution_claim=true` or record Clay prize acceptance from this intake layer.

All three seeded claims begin with:
- `independent_review_state = NOT_STARTED`
- `reproduction_state = NOT_RUN`
- `cmi_prize_acceptance = NOT_RECORDED`
- `solution_claim = false`

## Research integrity limits

- A Lean check establishes that a kernel accepts a particular encoded proposition under its imports and axioms. It does not prove that the encoded proposition is the exact Millennium problem.
- A source URL is not an ingested artifact. No SHA-256 is asserted until the exact bytes and revision are captured.
- Reviewer identity, review scope, conflicts, and reports must be independently supplied and preserved.
- The intake snapshot is dated and is not a live feed of Clay status.
