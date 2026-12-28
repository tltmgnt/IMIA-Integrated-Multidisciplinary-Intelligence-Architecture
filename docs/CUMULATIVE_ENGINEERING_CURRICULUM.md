# IMIA Ω∞ Cumulative Engineering & Research Curriculum

## Purpose

This curriculum converts verified engineering and research experience into reusable learning. It complements, and does not replace, the Mathematics Research Curriculum, Verification Policy, and existing research-cycle documentation.

The curriculum is cumulative: a new lesson links to prior lessons, records what changed in understanding, and preserves unresolved obligations. It is not a claim that the system learns autonomously or that a passing workflow proves scientific validity.

## Governing rules

1. Inspect the exact repository, branch, pull request, and commit before changing code.
2. Reproduce failures and diagnose root causes before proposing repairs.
3. Compare plausible hypotheses and record rejected approaches.
4. Keep Rust as the primary executable engineering language where applicable; use Lean for formal definitions and proofs; use Python for independent references and adapters.
5. Preserve existing specifications, tests, and workflow gates. Never weaken checks merely to obtain a green result.
6. Separate runtime tests, contracts, formal compilation, theorem review, adversarial testing, and independent reproduction.
7. Bind every evidence record to an exact source commit and relevant toolchain/environment.
8. Invalidate or rerun evidence when its source or relevant environment changes.
9. Distinguish bounded computation from unrestricted claims and proof-checker acceptance from statement fidelity.
10. Never merge, approve, close, or promote a claim without the required authorization and evidence.

## Curriculum module record

Every substantive completed cycle should create or update a module using this record:

| Field | Required content |
|---|---|
| Module ID and title | Stable identifier and concise learning objective |
| Work item | Repository, issue, PR, research campaign, or experiment |
| Exact source | Full commit SHA and relevant baseline SHA |
| Objective | What was intended |
| Failure or challenge | Observed behavior, diagnostics, or unanswered question |
| Root cause | Evidence-backed explanation; use UNKNOWN when unresolved |
| Hypotheses | Competing explanations and reasons for rejection/selection |
| Attempts | Changes tried, including unsuccessful approaches |
| Corrective method | Minimal justified repair or research method |
| Verification | Commands, versions, results, logs, and artifact references |
| Adversarial review | Counterexamples, boundary tests, and unresolved attack surface |
| Independent reproduction | Independent actor/environment and exact outcome, or NOT PERFORMED |
| Assumptions and limitations | Scope, axioms, bounds, dependencies, and known gaps |
| Reusable lesson | Technique that may transfer to future work |
| Follow-on work | Next justified task and prerequisites |
| Governance state | Proposed, under review, supported, reproduced, validated, stable, assured, rejected, inconclusive, or further testing |

Do not invent missing fields. Use explicit NOT RUN, NOT AVAILABLE, UNKNOWN, or INCONCLUSIVE values.

## Suggested module progression

- E1 — Repository and baseline integrity: branches, ancestry, immutable commit identity, and exact-head evidence.
- E2 — Failure reproduction and diagnosis: parser, compiler, test, contract, semantic, environmental, and evidence failures.
- E3 — Minimal repair engineering: hypothesis comparison, scope control, regression protection, and rollback reasoning.
- E4 — Rust implementation assurance: executable behavior, contracts, interfaces, and resource constraints.
- E5 — Lean formal assurance: definitions, theorem statements, proof dependencies, axioms, and trusted computing base.
- E6 — Adversarial verification: malformed inputs, boundary conditions, counterexamples, mutation and negative testing.
- E7 — Independent reproduction: clean-room builds, separate references, and reviewer independence.
- E8 — Evidence and governance: provenance, manifests, claim-state boundaries, and stale-evidence invalidation.
- E9 — Research-method selection: exact, analytic, structural, computational, probabilistic, numerical, and conditional routes.
- E10 — Integrated research cycle: discovery through representation, hypothesis, experiment, challenge, verification, reproduction, and review.

These are proposed learning modules, not completed achievements. Mark a module complete only when its own acceptance criteria and evidence are recorded.

## Failure-to-learning loop

Inspect → Reproduce → Diagnose → Compare hypotheses → Repair or revise → Test → Prove where applicable → Adversarially challenge → Independently reproduce → Record evidence → Review → Update curriculum.

A failed or interrupted cycle can still contribute a lesson, but its technical objective must remain open.

## Evidence interpretation

- A successful CI job establishes only that its declared checks passed for the checked-out revision.
- A Lean build establishes elaboration/build success for the configured target, not correctness of an informal interpretation.
- A proof establishes the encoded proposition under its assumptions and trusted computing base.
- A digest supports integrity comparison; it does not establish authenticity or truth.
- A bounded search result applies only to its declared finite domain and budget.
- Agent consensus is not independent verification.

## Current implementation boundary

The companion workflow .github/workflows/curriculum-evidence.yml records run context, exact source identity, commit-level changed paths, and (for a completed CI-triggered run) the parent workflow conclusion. It uploads a curriculum intake artifact; it does not automatically write curriculum lessons, judge proof validity, promote claims, or modify pull requests.

Human review remains required before a lesson is accepted as verified knowledge.


## E11 — Universal assurance workflow: test-scope and dependency fidelity

**Work item:** IMIA repository, PR #973 — Universal Assurance Control Plane.

**Diagnostic source commit:** `ddae604d847b32db3731de4acb8822e76590e07a` (PR head at inspection).

**Baseline:** `82a32742e55e335a94e2fb51175937aa043f83fe` (PR base at inspection).

**Objective:** Run reusable language adapters without misclassifying unrelated repository debt or omitting dependencies required by the declared test suite.

**Observed failures:** The self-test failed in Rust formatting because existing files `assurance/src/lib.rs` and `assurance/src/main.rs` were not rustfmt-clean. Python test collection failed while importing `scripts/tic_annotation_report.py`, which explicitly requires the `annotation-test` extra. The aggregate correctly returned FAIL while schema validation succeeded.

**Root cause:** The Rust adapter ran a repository-wide formatting check for a PR that changed only workflow/documentation/schema files; the Python adapter installed only `.[dev]` despite the repository declaring additional test extras.

**Competing hypotheses:** (1) Format debt should be mass-formatted in this PR; (2) formatting should be scoped to Rust-affecting PRs while Clippy/tests remain active; (3) formatting should be removed. The minimal selected method is (2), preserving strict formatting on Rust-source/manifest changes and push runs. Removing formatting is rejected. Python test extras are installed explicitly from project metadata.

**Attempts:** Initial CI reproduced both failures. No code or test assertions were weakened. The repair updates adapter scope and dependency installation.

**Verification evidence:** Initial run `52197892287` failed Rust format and Python test collection; Lean build and JSON Schema validation passed. Corrected-run evidence is pending at this curriculum revision.

**Adversarial findings:** The result generator preserved both failures and did not turn skipped Node/Go adapters into passes. Schema validity alone did not imply the aggregate passed.

**Independent reproduction:** NOT PERFORMED.

**Assumptions and limitations:** The Rust format gate uses PR base-to-head path comparison; Clippy and tests continue across all discovered Cargo manifests. Python extras are explicitly enumerated; future optional test groups must be added when introduced. No evidence here establishes scientific or unrestricted mathematical correctness.

**Reusable lesson:** A universal adapter must align its check scope with the changed component and install the repository-declared dependencies needed to execute tests. Keep the gate strict where relevant; represent non-applicability explicitly rather than silently weakening checks.

**Outstanding work:** Await corrected self-test, inspect all adapter results, add focused negative tests for failed/missing profiles and evidence integrity, and update this module with the final exact commit and run evidence.

**Governance state:** FURTHER TESTING.
