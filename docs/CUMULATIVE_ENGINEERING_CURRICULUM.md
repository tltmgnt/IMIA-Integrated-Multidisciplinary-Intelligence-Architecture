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


## PR #983 — D11-R05 sparse semantic-neighborhood compiler record

- **Work item:** PR #983, D11-R05 — compile local transition circuits from semantic neighborhoods.
- **Repository:** `tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture`.
- **Implementation branch:** `feat/d11-r05-sparse-uniform-circuit-compiler`.
- **Observed source HEAD:** `c8c6e019143b1b64277e9ce10dda6b0a7cfcadd6`.
- **Baseline:** `main` at `15f66f118267ce25e590a3bbace5c5ad4bf22e10`.
- **Objective:** Compile each local transition output by enumerating satisfying semantic three-cell neighborhoods and encoding each as a complete signed minterm, then establish exact correspondence and a gate-count bound.
- **Observed CI failures:** Lean compilation reports three errors in `SingleTapeSparseTransitionCircuit.lean`: (1) line 64, a `change` tactic target is not definitionally equal to the filtered-list expression; (2) line 150, a mapped-list existential witness has a product-shaped membership witness that does not match the expected list-map witness; (3) line 172, `omega` cannot derive the requested gate-count inequality from the supplied constraints. The relevant CI log is run `52244123343`, job `161560125560`. A separate Lean formal-check job also failed on the same source module; see run `52244123339`, job `161560125830`.
- **Root cause classification:** FORMALIZATION / PROOF-ELABORATION. The failures are in proof normalization, witness extraction, and arithmetic-bound derivation. The mathematical/compiler specification itself has not yet been shown false or correct by these failures.
- **Competing hypotheses:** (a) the sparse semantic compiler is incorrectly specified; (b) the specification is sound but the proof's list/Finset normalization and witness extraction do not match Lean's elaborated expressions; (c) the gate-count estimate needs an explicit intermediate cardinality/length lemma. Current diagnostics support (b) and (c) as local proof-engineering hypotheses, but they are not yet independently established.
- **Implementation under review:** Adds `SingleTapeSparseTransitionCircuit.lean`, imports it through `IMIA.lean`, and routes local output compilation and the finite-window gate-bound proof through sparse semantic minterms. The declared bound is in explicit finite machine-interface cardinalities; it is not yet a bit-complexity bound in the encoded machine-description length.
- **Failed approaches:** The current `change`-based normalization and direct existential extraction do not elaborate as written. The direct `omega` call does not have sufficient linear constraints. No successful repair is recorded yet.
- **Regression and verification evidence:** Multiple non-Lean CI checks passed at the observed SHA, including Rust assurance, GUDHI independent reference, annotation governance, independent SymPy reference, C++ CNF witness verifier, finite bridge, Lean equivalence, and real Lean replay. The main CI and three-language assurance workflows failed because Lean build failures remained. These are historical results for `c8c6e019143b1b64277e9ce10dda6b0a7cfcadd6`, not evidence for later commits.
- **Canonical polynomial coefficients:** A separate check was reported failing in the PR snapshot, but the available log excerpt did not establish its root cause. Record as UNKNOWN; inspect its own run/job log before repair. Do not conflate it with the three Lean proof errors.
- **Adversarial review:** NOT PERFORMED for the new sparse compiler. Required cases include empty satisfying-neighborhood sets, all neighborhoods satisfying, malformed/noncanonical raw assignments, duplicate semantic encodings if possible, zero-sized or singleton finite interfaces, and gate-count boundary cases.
- **Independent reproduction:** NOT PERFORMED.
- **Assumptions and limitations:** The current theorem concerns finite types and the declared local interface. The gate bound is not yet lifted to a polynomial-in-description-length theorem. No P vs NP conclusion follows from this work.
- **Reusable lesson:** When proving a finite semantic enumeration compiler correct, normalize Finset-to-List filtering explicitly, derive map-membership witnesses with the exact product/tuple shape, and expose arithmetic cardinality/length bounds as named lemmas before invoking automation. Treat each elaboration error as a distinct proof obligation.
- **Outstanding work:** Repair the three Lean proof errors minimally; inspect the canonical-coefficients failure independently; add adversarial tests for boundary neighborhoods; run Lean and full CI at the new exact PR head; independently reproduce the compiler correspondence and gate bound; update this record with exact evidence and limitations.
- **Governance state:** UNDER REVIEW; technical acceptance not established.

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


## PR #983 application — cumulative workflow and evidence integration

- **Work item:** Apply the IMIA Ω∞ master workflow instruction to PR #983 without replacing or weakening its D11-R05 technical acceptance checks.
- **Implementation branch:** `feat/d11-r05-sparse-uniform-circuit-compiler`.
- **Implementation source SHA before this curriculum entry:** `bff20cd599486c876f481daf1527408aca218411`.
- **Baseline:** `main` at `15f66f118267ce25e590a3bbace5c5ad4bf22e10`.
- **Changes:** Canonical master instruction referenced by `AGENTS.md`; central evidence intake integrated; manifest JSON Schema, standard-library validator, and regression tests included; CI now runs manifest-contract tests and an exact workflow-name coverage check; the `workflow_run.workflows` list enumerates all 46 repository workflows.
- **Coverage safeguard:** `scripts/validate_workflow_run_coverage.py` fails when a workflow is added, renamed, or removed without updating the central completion-event list. This converts a maintenance convention into an executable CI contract.
- **Evidence behavior:** Intake records exact source and baseline identities, parent workflow job/step conclusions, artifact metadata, manifest digest, and an explicit incomplete-collection state. It does not infer root cause or promote claims.
- **Verification:** New CI run for the integration commit is pending at the time of this record. The central intake workflow itself produced a completed push run with zero jobs during initial integration; the trigger behavior remains INCONCLUSIVE and must be diagnosed from GitHub Actions annotations/logs before relying on that listener. The independent CI contract job has been added to ensure the validator is exercised by the existing PR CI.
- **Known limitation:** GitHub Actions artifact retention remains 90 days. Permanent archival requires a separately governed destination.
- **Governance state:** UNDER REVIEW. Do not mark the integration complete until the manifest tests, workflow coverage check, and existing PR checks have results on the exact final SHA.


## E12 — Universal eventuality runtime controls — IN PROGRESS

- **Work item:** PR #983, D11-R05 plus universal event lifecycle/assurance integration.
- **Repository/branch:** \`tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture\`, \`feat/d11-r05-sparse-uniform-circuit-compiler\`.
- **Baseline:** \`15f66f118267ce25e590a3bbace5c5ad4bf22e10\`.
- **Initial implementation SHA:** \`54ac6056e36a5f97db1e06775087634f51401b83\` (Rust event lifecycle/journal/coverage primitives).
- **Objective:** Add executable event-state validation, append-only recovery-aware records, and explicit six-dimension eventuality coverage without duplicating the canonical 160-event catalog, ResearchEventStore, CampaignEvidenceRegistry, or TECT-X.
- **Initial TGA-Ω gaps:** The repository already had a 160-event catalog, event schema, state-transition specification, fault-injection and recovery plans, ResearchEventStore, CampaignEvidenceRegistry, and a Rust assurance crate. The Rust assurance crate had only a small fixed Event-to-Response mapping; it lacked a general typed event record, guarded lifecycle transitions, durable append interface, and event coverage accounting. This is a scoped gap, not a claim that the entire event architecture was absent.
- **Implementation:** Added \`assurance/src/eventuality.rs\` and exported it from \`assurance/src/lib.rs\`. It defines typed lifecycle/verification/severity/governance states, event record validation, guards for legal lifecycle transitions, a sequence-checked append-only journal with restart reads and fail-closed parsing, explicit unknown-event representation, CampaignEvidenceRegistry reference requirement for reproduction, and six separate coverage dimensions.
- **Authority boundaries:** Journal persistence is local append-only durability, not cryptographic tamper proof. CampaignEvidenceRegistry remains authoritative for reproduction; TECT-X remains authoritative for claim governance; the existing ResearchEventStore is not replaced.
- **Lean specification:** Added `formal/lean/IMIA/Assurance/EventualityLifecycle.lean` and imported it from `formal/lean/IMIA.lean`. Theorems specify acceptance-guard soundness, absence of direct CREATED-to-CLOSED_ACCEPTED transition, and exception/success-terminal separation. Lean compilation is NOT RUN at this report point; correspondence to Rust is NOT PROVED.
- **Tests added:** Illegal transition rejection; verified-state evidence/digest requirements; reproduction registry reference requirement; unclassified promotion rejection; append/reopen/duplicate protection; truncated journal rejection; concurrent-writer lock rejection; per-dimension coverage, exact-commit implementation/test references, and justified exclusions. Catalog CI now validates the catalog and event-record schemas with Draft 2020-12 JSON Schema and checks a valid/invalid event-record example.
- **Verification:** NOT RUN locally in this execution environment. Exact-head Rust CI is required before marking these tests PASS. The current catalog validation workflow and exact-head event schema validation must also run. The Lean formal specification is authored but aggregate Lean compilation is NOT RUN; Rust/Lean correspondence and cross-language conformance are NOT PROVED.
- **Adversarial / independent reproduction:** NOT RUN.
- **Residual risks:** The catalog's 160 entries are not all mapped to runtime handlers/tests. Journal append serialization uses a create-new lock file; crash-left lock recovery requires explicit operator handling. The journal is not cryptographically tamper-evident. The CampaignEvidenceRegistry link is checked for a reference marker only; registry resolution is not integrated into this Rust module. TECT-X governance is represented in the event record but is not called by the module. Per-event test ledger, fault injection across persistence/resource/concurrency cases, C++/Lean cross-language conformance, and formal state-machine correspondence remain open.
- **Governance:** UNDER REVIEW. No event is marked PASS solely because it is catalogued or because generic lifecycle tests exist.
- **Reusable lesson:** Reuse canonical catalogs and authorities; implement generic event contracts as a separate executable layer; require exact input/evidence for verification and existing reproduction authority references; distinguish append-only durability from tamper evidence; compute coverage dimension-by-dimension at an exact commit.

## E13 — Lean noncomputable dependency diagnosis and minimal declaration repair — VALIDATED

- **Work item:** PR #983, D11-R05 finite-window global circuit-layer gate-count formalization.
- **Repository:** `tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture`.
- **Implementation branch:** `feat/d11-r05-sparse-uniform-circuit-compiler`.
- **Baseline for this repair:** `23c85a0c452db9c1ea9582746435b4473d18bc53`.
- **Repair source SHA:** `c7edf08ef668bdb292dce535b130901dab3c49e2`.
- **Merged PR:** #983; merge commit `58809616ceeb526c60c06bfcfe1cfac79cd6d942`; merged 2026-12-28.
- **Objective:** Restore Lean compilation of the finite-window circuit-layer gate-bound module without weakening its mathematical statements or bypassing formal checks.
- **Observed failure:** The full formal build failed at `formal/lean/IMIA/PvsNP/SingleTapeFiniteWindowGlobalCircuitLayerSize.lean:24:4` with: `failed to compile definition; consider marking it as 'noncomputable' because it depends on 'instFintypeTMCell', which is 'noncomputable'`.
- **Root cause:** The definition `finiteWindowLocalGateBound` depended on a noncomputable finite-type instance (`instFintypeTMCell`) but was declared as an ordinary computable definition. This was a declaration computability mismatch, not a failed theorem or counterexample to the gate-count proposition.
- **Competing hypotheses:** (a) the gate-count theorem was mathematically false; (b) a proof tactic or normalization step was invalid; (c) the definition's computability declaration was inconsistent with a noncomputable dependency. The diagnostic explicitly identified (c), so the theorem-falsity hypothesis was not supported by this failure.
- **Diagnostic method:** Added bounded, target-first Lean build diagnostics to the `three-language-assurance` and `canonical-polynomial-coefficients` workflows. Each workflow builds `IMIA.PvsNP.SingleTapeFiniteWindowGlobalCircuitLayerSize` before the aggregate `IMIA` target, prints the first relevant compiler diagnostics on failure, and uploads the full log even on failure. The resulting artifact exposed the exact declaration error.
- **Corrective change:** Marked `finiteWindowLocalGateBound` as `noncomputable`, matching its dependency. Also simplified the wire-replacement proof by removing an unnecessary `hmap` simplifier argument from the `cases`/simp proof. No theorem was deleted, weakened, admitted, or replaced with an axiom.
- **Verification:** At exact repair SHA `c7edf08ef668bdb292dce535b130901dab3c49e2`, all 13 reported PR checks completed successfully: `lean-formal`, `real-lean`, `lean-equivalence`, `canonical-coefficients`, `finite-bridge`, `independent-sagemath-quiver-reference`, `rust-assurance-core`, `rust-contract`, `cpp-cnf-witness-verifier`, `python-adapter`, `validate-eventuality-catalog`, `researchos-integration`, and `check`. PR #983 was subsequently merged at merge commit `58809616ceeb526c60c06bfcfe1cfac79cd6d942`. This is CI evidence for the configured checks at the repair source SHA; it is not independent mathematical review of every theorem's intended interpretation.
- **Adversarial review:** NOT PERFORMED specifically for this repair. The workflow diagnostics improve failure observability but are not adversarial proof testing.
- **Independent reproduction:** NOT PERFORMED.
- **Assumptions and limitations:** The `noncomputable` modifier permits the definition to depend on the existing noncomputable instance; it does not add computational content or establish a complexity-theoretic result. The finite-window gate bound remains scoped to the declared finite machine interface. It does not by itself establish a uniform polynomial-time simulation in machine-description bit length, and it implies no P-versus-NP conclusion.
- **Reusable lesson:** When Lean reports that a definition depends on a noncomputable instance, first inspect the dependency chain and declaration boundary. If the mathematical object is legitimately noncomputable, mark the definition `noncomputable` rather than changing theorem statements or introducing axioms. Preserve the full compiler log and isolate the failing module before building the aggregate library.
- **Follow-on work:** Keep the focused module build as an early CI gate; retain the full diagnostic artifact; periodically verify that the workflow still uploads logs on both success and failure; obtain independent review of the formal statement and its assumptions before making stronger mathematical claims.
- **Governance state:** VALIDATED for the recorded root-cause repair and the listed exact-SHA CI checks; independent reproduction and adversarial review remain outstanding.



## PR #1005 — E17 pinned DRAT-trim evidence hardening — IN PROGRESS

- **Work item:** Strengthen the provenance and reproducibility record for the pinned external DRAT-trim differential path already introduced by PR #1004.
- **Repository / PR:** `tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture`, [PR #1005](https://github.com/tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture/pull/1005).
- **Reconciliation:** PR #1004 merged the initial pinned-reference implementation into `main` at `94e39e25ee8b15fc1e81743ee945ebec97625ed7`. PR #1005 was force-rebased onto that exact main commit to eliminate duplicate/conflicting implementation history. This follow-up retains only the additional evidence-manifest hardening.
- **Initial PR #1005 head before reconciliation:** `ca690861ffb038a916624f120fd94eb6b15c237c`.
- **Baseline after reconciliation:** `94e39e25ee8b15fc1e81743ee945ebec97625ed7`.
- **Objective:** Bind the three-way DRAT evidence to the exact reference checkout, all checker binaries, every source/proof input, and every checker invocation/result.
- **Observed gap:** The merged E17 harness recorded source/proof digests and selected binary digests but did not retain the Rust binary digest, exact command argv, per-checker exit codes, normalized output excerpts, or a verified checkout identity inside the JSON manifest. It also raised on the first mismatch before writing the completed diagnostic manifest.
- **Repair:** Upgrade the evidence schema to `imia-drat-three-way-differential-v2`; record reference checkout HEAD and binary digest, Rust/C++17/reference binary digests, exact argv, exit codes, verdicts, durations, bounded stdout/stderr, per-case input digests, agreement flags, and a failure list. The harness writes its JSON evidence before returning a failing exit code. CI now builds the Rust release binary explicitly and passes the reference checkout path for independent HEAD verification.
- **Reference semantics:** Use DRAT-trim forward mode (`-f`) to check additions in sequence. Negative fixtures use satisfiable source formulas to avoid the reference's trivial-UNSAT shortcut. Out-of-range proof-variable policy is excluded from the shared three-way corpus because the bounded IMIA profile and reference parser have different accepted domains; Rust/C++ tests continue to exercise IMIA's strict range rule.
- **Validation required:** Exact-head workflow must pass strict C++ build, pinned reference checkout/build, all three-way cases, Rust regression suite, sanitizer suite, and artifact upload. The uploaded artifact must be inspected for all required manifest fields and hashes.
- **Adversarial review / independent reproduction:** NOT PERFORMED until an independent reviewer reproduces the pinned build and challenges the corpus/manifest on a separately administered environment.
- **Limitations:** Finite differential evidence does not prove checker equivalence or correctness. Binary DRAT, LRAT, and solver-specific extensions remain outside scope. Artifact retention is governed by GitHub Actions retention settings; it is not permanent archival.
- **Governance:** UNDER REVIEW; keep PR #1005 in draft and unmerged until exact-head CI and independent review complete.
- **Reusable lesson:** When a base branch already contains the primary implementation, rebase and narrow the follow-up to a distinct assurance gap. Preserve complete failure evidence before returning nonzero, and bind every verdict to the exact executable, reference source, and byte-identical test inputs.


## E14 — E25-06 Linux isolated solver resource enforcement — IN PROGRESS

- **Work item:** [PR #1030](https://github.com/tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture/pull/1030), E25-06.
- **Repository / branch:** `tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture`, `feat/e25-06-linux-resource-limits`.
- **Baseline:** `cbdf95b73081256dc326033342699fce8fbb90d0`.
- **Observed baseline head:** `1b0654618d327da1a66b807ca358195fc24ceea4`.
- **Latest source head at this record:** `d0c7221745f4c3f1b6855700dc14910e5794b2cd` (includes current-head missing-pipe cleanup and matrix update).
- **Objective:** Add Linux-only process-group containment and inherited per-process CPU, address-space, file-size and open-file limits without changing E25-04/E25-05 public APIs.
- **Initial TGA-Ω gaps:** The isolated runner applied rlimits and bounded stream retention, but lacked complete executable eventuality traceability, exact-head formatting/test evidence, explicit handling of stdin/output-worker I/O failures, and tests observing all four inherited limits. Process-group escape, non-Linux enforcement, memory/file/descriptor exhaustion behavior, and durable per-run event records remain outside the implemented boundary.
- **Observed failure:** At head `1b0654618d327da1a66b807ca358195fc24ceea4`, hosted Rust CNF workflow run `52413042180`, job `162129594419`, failed at `cargo fmt -- --check`. The formatter reported multiline layout changes in `e25_isolated.rs` and module ordering in `lib.rs`; test and Clippy steps were skipped. The failure was reproduced from the actual hosted log, not inferred from a summary.
- **Root cause:** Rustfmt nonconformance in newly added Rust source. The earlier report had not established test execution and was corrected by recording the failure as a blocker.
- **Corrective implementation:** Applied hosted formatter corrections and restored module ordering. Added explicit handling for stdin writer errors, stdout/stderr drain errors, and worker-channel disconnection; the process group is cleaned up before returning those errors. Added regressions for observing the inherited CPU/AS/FSIZE/NOFILE settings and for stdin broken-pipe handling. Missing stdout/stderr/stdin pipe handles now cause best-effort process-group termination and direct-child reaping before returning an explicit error. Renamed the resource validation test so it no longer claims an unimplemented overflow case.
- **Eventuality traceability:** Extended the existing E25 matrix with 15 stable E25-06 scoped eventualities. The canonical 160-event catalog and schemas were reused rather than duplicated. Each scoped row distinguishes present tests from unimplemented fault injection and known process-group escape limitations.
- **Failed approaches / lessons:** The first hosted run exposed formatting defects before any Rust tests could execute. A boolean check of `recv_timeout(...).is_err()` would also have collapsed I/O errors and worker disconnections into an undifferentiated timeout/success path; the repair now distinguishes timeout from returned I/O error and disconnected worker.
- **Verification:** Rust CNF run `52416133662` at `4da125f913ad46948b7a2bf8f3f8db31aa5f3b2a` failed at formatting; tests and Clippy were skipped. After a main-branch merge advanced the head to `6639a55c639e376076642d003ec0aa99b2df244f`, current PR workflow runs reported `action_required` with no jobs exposed: Rust CNF `52416808948`, Lean-to-Rust bridge `52416808868`, C++17 DRAT `52416808805`. This connection has no workflow-approval action. The subsequent missing-pipe cleanup and matrix updates advanced the branch again; all prior exact-head evidence is stale. No current-head test, Clippy, Lean bridge, or independent checker pass is claimed. No local Rust toolchain is available in this execution environment.
- **Adversarial review:** Regression cases are authored for output caps, normal completion, CPU limit, descendant-held pipes, invalid zero limits, inherited-limit observation and stdin broken pipe. Missing-pipe cleanup is implemented but lacks fault-injection coverage. Memory allocation failure, file-size exhaustion, descriptor exhaustion, spawn/rlimit failure, process-group escape and worker panic injection remain NOT IMPLEMENTED/NOT TESTED.
- **Independent reproduction:** NOT PERFORMED.
- **Formal proof:** NOT PROVIDED. The process-group and rlimit implementation is not a complete hostile-code sandbox and is not formally proved.
- **Residual risks:** Process groups can be escaped via session creation; rlimits are per-process limits and do not supply aggregate cgroup accounting; RLIMIT_AS is virtual address space rather than RSS; no durable event journal is emitted by this runner; the result struct does not itself authorize SAT/UNSAT evidence.
- **Governance state:** IN PROGRESS / BLOCKED ON EXACT-HEAD CI. Do not merge or promote E25-06 until formatting, tests, Clippy, and review gates pass. This work makes no P-vs-NP claim.
- **Reusable lesson:** Treat the workflow log as primary evidence; never infer tests passed when formatting prevented their execution. Preserve worker I/O errors separately from timeout, and enumerate unsupported containment boundaries explicitly.
- **Next action:** Obtain repository workflow approval so exact-head Rust CNF, Lean fixture bridge and independent reproduction jobs can run on the latest head; inspect their logs; fix any formatting/compile/test/lint failures; then test resource-exhaustion and process-escape cases before declaring full E25-06 acceptance.

## Engineering cycle — PR #1024 E25-06 Linux process isolation

**Status: implementation repaired; named exact-source hosted tests pass; full assurance pending.**

- Work item: [PR #1024](https://github.com/tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture/pull/1024), draft and unmerged.
- Learning objectives: Linux process-group lifecycle, inherited POSIX rlimits, Rust libc ABI typing, unsafe `siginfo_t` access, bounded pipe-drain deadlines, and exact-head failure diagnosis.
- Observed failures and root causes: (1) `setrlimit` resource identifiers were typed as `c_int` instead of `__rlimit_resource_t`; (2) `siginfo_t::si_pid()` required an explicit unsafe block; (3) a literal `\\n` in a line comment swallowed the `waitid` success return and caused false `Success (os error 0)` errors.
- Corrective methods: use the exact platform ABI type; keep unsafe access narrowly scoped and documented; verify actual source bytes and line boundaries when an apparently successful syscall falls through; keep the child unreaped until process-group cleanup, then reap it.
- Exact-source evidence at `c1de0d7ae2c3fdfd7a617cc7f26bde762c42c3e5`: 108 Rust library tests passed, 0 failed; additional test targets of 2, 4, and 5 tests passed; C++17 strict differential and pinned DRAT-trim comparison passed; sanitizer job passed.
- Failed approaches: initial manual ABI typing; an incorrectly escaped newline in the safety-comment edit. Both were corrected and their failures retained in the continuity register.
- Scope limits: no aggregate tree quotas, no defense against process-group escape, no namespaces/seccomp/cgroups/filesystem/network policy, and no VM/container sandbox. This is not a complete hostile-code sandbox.
- Outstanding obligations: exact-head rustfmt, all-target Clippy, and dedicated Rust CNF companion verification; explain the workflow-level CI/curriculum failures that exposed no jobs; independent reproduction and adversarial review. Do not mark this cycle complete until those obligations are met.
- Scientific boundary: no claim about P=NP or P≠NP follows from this implementation or its tests.


### PR #1024 — E25-06 expanded regression coverage

- **Implemented commit:** `cf390dc4acf3a2123c1dc590b23733531218d36c`.
- Added high-volume stdout/stderr regression coverage to verify independent retained-byte caps while both pipes continue draining, and expanded invalid-limit coverage to all four resource fields.
- Historical formatting failures were confirmed from jobs `162080527514` and `162080532450`; both failed before Rust tests/fixture consumption due to rustfmt differences in `e25_isolation.rs`. The later format repair is recorded above; it is not a substitute for running the new tests at this new exact head.
- **Status:** IMPLEMENTED; exact-head formatting, tests, Clippy, and full PR assurance PENDING. Preserve the known limitation that process groups and per-process rlimits do not constitute complete hostile-code containment.
### PR #1024 — E25-06 resource-limit enforcement coverage

- **Implementation commit:** `70744483534396e2f32376b87aae56e708fa496d`.
- Added two Linux regression tests: one observes inherited address-space and open-file limits from the solver shell; the other verifies a descendant's file write is capped by the kernel's inherited `RLIMIT_FSIZE`.
- Existing CPU exhaustion test covers `RLIMIT_CPU`; existing invalid-input test checks zero values for all four configured resource limits.
- **Verification:** tests are IMPLEMENTED at this commit. Exact-head rustfmt, all-target cargo tests, and Clippy have not yet been observed for this commit. No pass is claimed.
- **Residual risks:** resource limits remain per-process; process-group escape and aggregate tree quotas remain outside this implementation. Independent reproduction and adversarial review remain pending.
- **Governance:** UNDER REVIEW. Do not mark E25-06 complete or promote the module to a hostile-code sandbox.


### PR #1030 — Module 12 registry/runtime assurance and E25-06 formatter repair

- **Current source commit:** `bb6827860c913f78ac5ae54869f111a6b048a6e8` (branch head after the source-only formatter correction; confirm current PR head before relying on this SHA).
- **Exact prior merge-candidate:** `7861d144f5a8ec09e22667be0355165d1f0cb5e3`, containing source head `07ba665203f7618ccc527d6fe238b6c4bb159057`.
- Rust CNF run `52416937484`, job `162142821327`, failed at `cargo fmt -- --check`. The exact diff was limited to the two missing-pipe error returns in `e25_isolated.rs`: rustfmt requires each short `SolverIsolationError::Wait` return on one line. Rust tests and Clippy were skipped.
- Lean-to-Rust fixture run `52416937294`, job `162142820277`, failed in its Rust validation step after Lean fixture generation. The job log must be treated as a formatter-gate failure until a fresh exact-head run establishes otherwise; it is not a Lean theorem failure.
- Applied the exact two-line formatter correction in commit `bb6827860c913f78ac5ae54869f111a6b048a6e8`. No behavior, test expectation, or CI gate was weakened.
- Independent E19 reproduction run `52416937334` passed its fresh-runner reproduction and evidence-manifest steps; C++17 DRAT run `52416937307` passed strict build, sanitizers, Rust/C++ differential checks, and pinned-reference comparison. These are separate DRAT assurance workflows, not validation of the E25-06 process runner.
- Universal Eventuality Registry run `52416937353` passed canonical catalog/registry validation, ResearchEventStore ingest bridge, Rust registry assurance, CNF input-integrity runtime tests, and the Rust assessment CLI bridge. This validates the registry foundation and selected bridge checks only; it does not establish six-dimensional runtime coverage for all 160 events or complete E001–E020 durable lifecycle governance.
- Exact-head reruns after `bb6827860c913f78ac5ae54869f111a6b048a6e8` are required. Until then, E25-06 Rust tests, Clippy, and Lean-to-Rust fixture validation remain PENDING. Independent reproduction of the E25-06 runner and formal proof of its process-containment properties are NOT established.
- Module 12 remains IN PROGRESS. The Module 13 durable event lifecycle vertical slice remains the next architecture milestone; this PR's runner must not claim durable event persistence or TECT-X authorization merely because the registry bridge workflow passes.


### PR #1030 — Module 12 exact-head verification update

- **PR branch head:** `22dae260d35ce0c1c60d23162d302c1993e5eaa6`; PR remains OPEN and DRAFT.
- **Rust CNF:** run `52418380991`, job `162147726306` — formatting, Rust tests, and Clippy all PASS. This resolves the previous formatter blocker and confirms the E25-06 regression suite executes in the CNF package workflow.
- **Lean/Rust fixture bridge:** run `52418381022`, job `162147726843` — Lean exporter build and Rust fixture validation PASS. Do not conflate this with a proof of the process runner.
- **Universal registry:** run `52418380994` — canonical registry validation, ResearchEventStore ingest bridge, Rust assurance, CNF input-integrity runtime tests/lint, and assessment CLI bridge PASS. This does not prove full six-dimensional coverage for all E001–E160 or complete TECT-X event lifecycle.
- **Independent E19 reproduction:** run `52418381014`, job `162147726317` — fresh-hosted Rust/C++/pinned DRAT reproduction, adversarial validator, manifest hashing/validation, and artifact upload PASS. Artifact ID `18101566396`; artifact name `e19-independent-drat-reproduction`. This is independent E19 DRAT evidence, not an independent E25-06 runner reproduction.
- **C++17 and formal-related checks:** strict build/differential and sanitizers passed in run `52418381029`; Lean equivalence and fixture checks passed. These verify their scoped components only.
- **Unresolved push workflows:** `ci.yml` run `52418377210` and `curriculum-evidence.yml` run `52418378773` both concluded FAILURE for this head, but GitHub returned no jobs and job-log retrieval returned 404. Root cause is therefore UNKNOWN; do not infer a source defect or call these passes. PR-associated checks were green; Copilot check `162150313632` was still IN_PROGRESS at last observation.
- **Residual E25-06 gaps:** no evidence yet for rlim_t boundary conversion, setrlimit/pre-exec failure injection, worker panic, non-Linux compilation, process-group escape prevention, or concurrency stress. Effective child rlimits and actual exhaustion behavior must be distinguished; do not claim all resource exhaustion modes tested. Runner-level durable event persistence and TECT-X authorization remain outside the implementation.
- **Status:** formatter repair and scoped Rust/Lean/registry/DRAT checks PASS; push workflow failures unresolved; independent E25-06 runner reproduction NOT PERFORMED; formal process-containment proof NOT PROVIDED. Module 12 remains IN PROGRESS. Do not merge until workflow-level failures are explained and remaining acceptance obligations are reviewed.


### E25-06 — process-group identity preservation repair

- **Work item:** PR #1030, branch `feat/e25-06-linux-resource-limits`.
- **Observed defect:** The normal-completion path used `Child::try_wait()`, which reaps the direct child before the later process-group kill. This reintroduced the PID/PGID reuse window previously identified and repaired in E25-06.
- **Repair hypothesis:** Observe child exit using Linux `waitid(WNOWAIT)`, signal the process group while the group-leader PID remains reserved, then reap with `Child::wait()`.
- **Implementation commit:** `f73249fe8ad5e19784f6e74e64d05377b23a4ba8`.
- **Regression:** Repeatedly observes an exited child without reaping and confirms that a subsequent wait returns the original exit code.
- **Verification:** Source change committed. No exact-head workflow run or commit status exists yet; rustfmt, tests, Clippy, adversarial lifecycle testing, and independent reproduction remain PENDING.
- **Governance:** IMPLEMENTED; NOT YET VERIFIED. No process-containment proof is claimed.
