# IMIA Ω∞ Cumulative Engineering & Research Curriculum

## Purpose

This curriculum converts verified engineering and research experience into reusable learning. It complements, and does not replace, the Mathematics Research Curriculum, Verification Policy, and existing research-cycle documentation.

The curriculum is cumulative: a new lesson links to prior lessons, records what changed in understanding, and preserves unresolved obligations. It is not a claim that the system learns autonomously or that a passing workflow proves scientific validity.

The repository-wide operating instruction is [IMIA Ω∞ — Cumulative Learning, Engineering & Research Curriculum Master Workflow Instruction](IMIA_OMEGA_CUMULATIVE_WORKFLOW_INSTRUCTION.md). It applies to every GitHub Actions workflow and research/engineering cycle; workflows should reference this canonical instruction rather than embed copies.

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

The central workflow `.github/workflows/curriculum-evidence.yml` captures pull-request and main-branch push intake, and listens for completion events from **all** workflows. It records the exact source SHA, first-parent baseline where available, commit-level changed paths, parent workflow identity/conclusion, and available runner/toolchain versions. It uploads an immutable per-run curriculum intake artifact.

This intake is provenance and review scaffolding only. It does not replace each workflow's technical test/proof artifacts, infer root cause from a failed status, automatically write curriculum lessons, judge proof validity, promote claims, or modify pull requests. Workflow completion status is not a substitute for inspecting job-level evidence.

Human review remains required before a lesson is accepted as verified knowledge or a claim is promoted.


## DRAT verification curriculum

### DRAT-01 — Test Fixture Integrity and Literal-Range Validation
- **Work item:** IMIA PR #978; follow-up branch `repair/drat-unit-deletion-assurance`.
- **Baseline:** `94c51577096e3a07c1ea9e6a74b6762c6874b9a0`.
- **Original implementation commit:** `784ad0d902978833b6f7413fad90906c36611883`.
- **Initial repair commit:** `94c51577096e3a07c1ea9e6a74b6762c6874b9a0`.
- **Root-cause finding:** The original regression fixtures used escaped backslash characters instead of actual newline/CRLF bytes and included an absent clause deletion whose literal was outside the declared variable range. The fixtures were defective; the literal-range validator was correct and must remain strict.
- **Fixture correction:** Construct byte strings with Rust newline escapes that produce LF/CRLF bytes; test multiline clauses and multiple records per line; reject unterminated/truncated records.
- **Strictness invariant:** For a formula declaring (n) variables, reject zero and every proof literal whose absolute value exceeds (n), including both signs.
- **Additional semantic gap found in follow-up:** The checker removed unit clauses on deletion, unlike the selected DRAT-trim compatibility profile, which ignores unit deletions. The follow-up changes this behavior without relaxing literal-range checks.
- **Evidence state:** Original PR exact-head workflows report success, but neither the main CI nor Lean fixture bridge executes the DRAT crate. Dedicated exact-head Rust and pinned-reference checks are added in the follow-up workflow; results remain pending until that workflow completes.
- **Formal correspondence:** NOT ESTABLISHED. Existing Lean CNF serialization fixtures do not formalize DRAT parsing, RUP, RAT, deletion, or Rust refinement.
- **Independent reproduction:** NOT PERFORMED at the original baseline; pinned DRAT-trim differential execution is added as a bounded CI check.
- **Governance:** UNDER REVIEW. Do not mark complete until exact-head Rust tests, Clippy, reference comparison, adversarial tests, and independent reproduction are evidenced.

### DRAT follow-on modules

| Module | Objective | Current state | Completion evidence required |
|---|---|---|---|
| DRAT-02 — DIMACS and DRAT Parser Assurance | Byte-accurate grammar, comments, LF/CRLF, multiline/multi-record, malformed/truncated input | PROPOSED | Parser corpus, strict negative tests, pinned profile comparison |
| DRAT-03 — RUP Verification | Unit-propagation conflict semantics and RUP acceptance | PROPOSED | Adversarial RUP corpus and independently checked cases |
| DRAT-04 — RAT Verification | Pivot, opposite-pivot enumeration, resolvents, tautologies | PROPOSED | Adversarial RAT corpus, reference comparison, proof review |
| DRAT-05 — Deletion Semantics | Absent, unit, duplicate, repeated, and empty-clause deletion | UNDER REVIEW | Exact documented profile and differential tests |
| DRAT-06 — Rust-to-Lean Correspondence | Formal representations and refinement obligations | PROPOSED | Lean definitions/theorems and explicit Rust correspondence |
| DRAT-07 — Independent DRAT Proof Checking | Pinned independent checker and reproducible byte-identical corpus | UNDER REVIEW | Pinned source/binary, hashes, commands, outputs, resolved mismatches |
| DRAT-08 — Adversarial and Resource-Boundary Verification | Malformed inputs, integer limits, large clauses, resource exhaustion | PROPOSED | Executed adversarial matrix, resource bounds, retained evidence |

