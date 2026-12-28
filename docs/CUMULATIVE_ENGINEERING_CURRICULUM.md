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
- E11 — Commit-bound workflow evidence intake: schema-validated manifests, baseline ancestry, parent job/step outcomes, artifact provenance, incomplete-evidence classification, and retention boundaries. **UNDER REVIEW** until the intake workflow and validator pass their repository CI checks and are reviewed.

### E11 implementation record — UNDER REVIEW

- **Work item:** IMIA repository-wide cumulative workflow integration.
- **Baseline:** `main` at `15f66f118267ce25e590a3bbace5c5ad4bf22e10`.
- **Implementation branch:** `feat/imia-cumulative-workflow-integration`.
- **Validated implementation snapshot:** `03254e18401acc3d94c08b28dea596195255367f` (PR #984 head at the time of the successful intake run; see the PR for later commits).
- **Objective:** Preserve commit-bound provenance and parent workflow job/step/artifact outcomes while making missing evidence explicit and providing a reusable curriculum review template.
- **Observed challenge:** Existing intake captured workflow conclusions and commit metadata but did not retain job/step-level conclusions or parent artifact metadata, and had no executable manifest contract validator.
- **Root cause:** The intake boundary was provenance-only and the manifest contract was documented but not mechanically checked. This was an evidence-collection gap, not a defect in the technical workflows being observed.
- **Competing hypotheses:** Per-workflow YAML duplication would provide direct links but would create broad maintenance churn; a central `workflow_run` listener preserves all existing workflows and collects completion context without changing their acceptance gates. The central listener is retained.
- **Implementation:** Extend the existing central workflow; add a JSON Schema, standard-library Python validator, regression tests, parent job/step and artifact metadata capture, baseline ancestry and PR-diff metadata, a per-run checksum, and a review template. Limit the Actions API token to trusted `workflow_run` events.
- **Verification:** On source SHA `03254e18401acc3d94c08b28dea596195255367f`, Curriculum Evidence Intake run `52245658908` passed. The standard-library regression suite reported **7 tests, OK**; the generated manifest passed `python scripts/validate_curriculum_evidence.py curriculum-intake/manifest.json`; artifact upload succeeded. Artifact `curriculum-intake-03254e18401acc3d94c08b28dea596195255367f-52245658908-1`, digest `sha256:ced0a05f92e6328cd28fc00a89d41ef55f2e5fea5d040f59e51323d591985652`. The PR-wide technical checks were still queued/in progress at this observation. The `workflow_run` parent-job/artifact API path was NOT APPLICABLE to this pull-request event and remains untested until a default-branch workflow completion is observed.
- **Adversarial review:** Tests cover malformed SHAs, missing job conclusions, unknown governance classifications, unauthorized claim promotion, partial artifact collection, and empty job listings. Further review must test API pagination, missing/expired artifacts, non-ancestor base commits, and failed/cancelled/skipped parent jobs.
- **Independent reproduction:** NOT PERFORMED.
- **Assumptions and limitations:** GitHub Actions artifacts have a 90-day retention window in this implementation; they are per-run records, not a permanent archive. Intake does not infer root cause, verify technical claims, promote curriculum modules, or replace parent workflow artifacts.
- **Reusable lesson:** Centralized completion-event intake can add provenance and curriculum review to existing workflows without duplicating prompt text or weakening their technical checks. A successful workflow conclusion remains scope-limited; job-level evidence and original artifacts must be inspected.
- **Outstanding work:** Pass CI on the exact PR head, inspect generated manifests and parent-job API capture, perform adversarial event-payload tests, and obtain human review. Do not mark E11 complete until these criteria are met.
- **Governance state:** UNDER REVIEW; technical acceptance pending.
- **Follow-on hardening (2026-12-28):** Added adversarial validator cases for non-ancestor/unknown baselines, partial collection without an error explanation, cancelled parent workflows, skipped jobs, expired artifact metadata, null job conclusions, parent conclusion/classification consistency, and NOT_APPLICABLE collection consistency. The validator now rejects a claimed full diff when baseline ancestry is false or unknown and rejects a successful parent conclusion classified as FAILED or as unrestricted success. Latest hardening commit: `fbeaa7ef92dfa3c48a281a7c95b1717e3cf05e4e`. **These new tests have not yet been observed passing in GitHub Actions; E11 remains UNDER REVIEW.**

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

The central workflow `.github/workflows/curriculum-evidence.yml` captures pull-request and main-branch push intake, and listens for completion events from **all** workflows. It records the exact source SHA, baseline SHA and ancestry result when available, target-commit paths, full PR paths when the base is an ancestor, parent workflow identity/conclusion, job and step conclusions, available artifact metadata, and runner/toolchain versions. The JSON record is governed by `schemas/curriculum_evidence_intake.schema.json` and checked by `scripts/validate_curriculum_evidence.py`; regression tests live in `tests/test_curriculum_evidence.py`.

Each run/attempt gets a distinct artifact containing the manifest, SHA-256 digest, and curriculum-contribution review template. The current GitHub Actions artifact retention is 90 days; this is a commit-bound per-run record during that retention window, not a permanent archive. Permanent retention requires a separately governed archival destination and policy.

This intake is provenance and review scaffolding only. It does not replace each workflow's technical test/proof artifacts, infer root cause from a failed status, automatically accept curriculum lessons, judge proof validity, promote claims, or modify pull requests. Missing parent job/artifact metadata is recorded as PARTIAL with errors, not treated as success. Workflow completion status is not a substitute for inspecting job-level evidence.

Human review remains required before a lesson is accepted as verified knowledge or a claim is promoted.
