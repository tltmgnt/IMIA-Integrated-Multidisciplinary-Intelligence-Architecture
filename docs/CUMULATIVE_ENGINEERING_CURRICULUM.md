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


## E12 — Lean executable parser diagnostics and reserved-identifier repair — UNDER REVIEW

- **Work item:** PR #1122, R25-24 shared Rust/Lean adversarial JSON differential corpus.
- **Repository:** `tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture`.
- **Baseline failure head:** `a7060e7b532bfccd11bf587d291361575908b500`.
- **Repair head:** `f60c6ae162120c0b3fb315b711f6c2d462c9c544`.
- **Current PR head when recorded:** `97c761f321c940a6aa4a6c5eead7951120bb5fa1`.
- **Objective:** Execute the exact shared Rust/Lean JSON differential corpus through the production Rust record deserializer and Lean byte decoder, while retaining exact failure diagnostics.
- **Observed failure:** The Lean library build passed, but `lean --run IMIA/Complexity/DRATWireJsonDecoder.lean` failed before reading either fixture. Run `52734649563`, job `163212555902`, step 5, emitted: `DRATWireJsonDecoder.lean:172:5: error: unexpected token 'variables'`; Lean 4.37.1 also warned that `variables` had been replaced by `variable`. Exit status was 1.
- **Root cause:** A local binding named `variables` used a Lean reserved identifier in the executable runner. The formal library build did not compile this `lean --run` entry point, so a successful library build did not detect the syntax error.
- **Competing hypotheses and observations:**
  1. **Malformed shared fixture:** Falsified for this failure. The parser error occurred while elaborating the Lean source, before the fixture was consumed.
  2. **Rust/Lean semantic disagreement:** Falsified as the cause of this observed failure. No case-level comparison ran before the source parse error.
  3. **Lean dependency/library build failure:** Falsified. The same run's Lean dependency build completed successfully.
  4. **Timeout or resource exhaustion:** Falsified. The fixture step exited with status 1 and a source-positioned parser diagnostic, not a timeout status.
  5. **Reserved identifier in the executable runner:** Supported by the exact diagnostic and warning.
- **Corrective method:** Rename the binding to `variableCount` and pass that value to `decodeJsonWireRecordsWithin`. No decoder semantics, expected verdicts, corpus records, or validation bounds were changed. Repair commit: `f60c6ae162120c0b3fb315b711f6c2d462c9c544`.
- **Diagnostic engineering lesson:** Split baseline and new-corpus executions into separate workflow steps; redirect verbose dependency-build output and emit bounded failure tails. A successful imported-library build is not evidence that a separate `lean --run` executable parses or executes.
- **Verification at repair head:** Dedicated bridge run `52734731864` completed successfully. Rust formatting, production wire-contract tests, and Rust differential tests passed. Lean dependency build passed. R25-23 fixture passed with six bounded records and 23 rejection cases. R25-24 Lean differential corpus passed all 20 cases. These results are bound to repair head `f60c6ae...`, not the later current PR head.
- **Independent reproduction:** The first clean-checkout attempt, run `52735411394` at head `8b90fc8a4776db84e5d0ad546e9c6be07ce0aa49`, passed Rust and both Lean fixture commands but failed when the evidence writer used a repository-root-relative path from the `formal/lean` working directory (`tee: build/r25-24-independent/lean-result.txt: No such file or directory`). This was an evidence-harness path defect, not a corpus failure. Commit `97c761f321c940a6aa4a6c5eead7951120bb5fa1` changed the writer to `$GITHUB_WORKSPACE/build/r25-24-independent`. The next clean-checkout run `52736261553`, job `163218034541`, checked out exact head `97c761f321c940a6aa4a6c5eead7951120bb5fa1` and passed the production Rust wire and differential tests, Lean dependency build, R25-23 fixture, and all 20 R25-24 Lean cases. It generated and uploaded artifact `18235670028` (`r25-24-independent-clean-checkout`), archive digest `sha256:64c22f6977c8196666ed645e079fee9ad92003ed91af20d8bb4516c044b3a78a`. The artifact's internal `SHA256SUMS` was independently checked with `sha256sum -c`; all four payload files passed. This is an independent clean-checkout execution of the same implementations and corpus, not an independent semantic implementation or proof.
- **Adversarial review:** The 20-case finite corpus passed at the repair head. The corpus does not establish all-input parser refinement, DRAT database-state simulation, general DRAT soundness, or P-vs-NP.
- **Assumptions and limitations:** CI uses the pinned Lean 4.37.1 toolchain and a 64-bit Rust source-line wire contract. Finite agreement covers only the checked cases. A clean-checkout execution of the same implementations is reproduction of execution, not an independently implemented semantic oracle.
- **Reusable lesson:** Compile and execute standalone Lean entry points explicitly; library target success does not cover files only invoked through `lean --run`. Treat parser diagnostics as a distinct root-cause class and preserve the smallest source-level repair.
- **Exact-head CI:** At head `97c761f321c940a6aa4a6c5eead7951120bb5fa1`, all 27 GitHub check runs completed successfully (27 success, 0 failed, 0 pending). This is the exact-head status at the time of recording; any subsequent source commit invalidates the exact-head CI inventory and requires revalidation.
- **Follow-on work:** Revalidate CI after this curriculum update; verify branch integration against main without rewriting history; obtain required review and human authorization before merge.
- **Governance state:** **UNDER REVIEW**. Do not mark complete until exact-current-head CI and the separate R25-24 clean-checkout reproduction pass, integration is reviewed, and remaining acceptance gates are closed.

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


## E25-07 — typed solver termination and output classification — UNDER REVIEW

- **Work item:** E25-07, branch `feat/e25-07-solver-exit-classification`.
- **Baseline:** `6e53d6f11ade289a4b21e4151cbc990c137276f6` (main after E25-06 PR #1024 merge).
- **Objective:** Distinguish nonzero exit, Unix signal termination, unknown termination, malformed solver output, timeout, and output truncation without changing E25-04/E25-05 public result structs.
- **Observed gap:** `SolverProcessResult.exit_code: Option<i32>` preserves normal exit codes but collapses signal termination and undecodable status into `None`; solver-output parsing exists for SAT assignment verification but there is no unified non-promoting run classifier.
- **Implementation:** Added `rust/imia-cnf/src/e25_status.rs` with typed process termination, strict single-status parsing, and precedence-aware run disposition. SAT/UNSAT strings remain reported-only states; SAT witness checking and UNSAT certificate checking remain separate E25-08/E25-09 obligations.
- **Regression tests authored:** Normal/nonzero exit classification, signal and unknown classification, malformed UTF-8/status/duplicate/unsupported records, timeout, truncation, SAT/UNSAT/UNKNOWN reports, and no promotion of partial output.
- **Verification:** NOT RUN at this record. Exact-head rustfmt, all-target Rust tests, Clippy with `-D warnings`, and hosted integration workflows are pending. Independent reproduction NOT PERFORMED.
- **Adversarial gaps:** Actual OS signal extraction, output encodings beyond UTF-8, solver-specific status variants, and cross-platform signal behavior require hosted platform validation. This module does not validate SAT assignments or UNSAT proofs.
- **Governance:** UNDER REVIEW; do not merge or promote until exact-head CI and review evidence are inspected.


### E25-07 repair cycle — Module 12 registry/runtime assurance alignment

- **PR / work item:** [#1032](https://github.com/tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture/pull/1032), E25-07 typed solver termination and output classification.
- **Baseline head:** `80748304fe362a1d96bb3b7cbcf3fe8eb60b9081`.
- **Observed failures:** Exact-head hosted Rust CNF workflow failed at `cargo fmt --check` because several test assertions were not rustfmt-formatted. The Lean-to-Rust bridge failed at the Rust compile step because a guarded match arm did not satisfy Rust exhaustiveness. The C++/Rust DRAT differential workflow also failed because the Rust binary could not compile; its C++ checker self-test passed, but no Rust differential comparison occurred. The registry assurance and fresh-host reproduction jobs also reported failure while building the same Rust target; their logs must be rechecked on the corrected head before assigning any independent root cause.
- **Root cause:** The `Exited { code } if code != 0` guard left the `ProcessTermination::Exited` enum variant non-exhaustive to the compiler. Separately, test formatting violated the repository's enforced rustfmt gate.
- **Competing hypotheses rejected:** No solver semantic defect was demonstrated by these failures. No evidence supports changing the DRAT checker, fixture semantics, or CI thresholds. The correct minimal repair is exhaustive matching plus canonical formatting; do not weaken the workflow or skip checks.
- **Repair:** Replaced the guarded arm with an unconditional nonzero-code arm after the explicit zero-code case; formatted the complete new module; added boundary tests for `i32::MIN`, `-1`, `1`, and `i32::MAX`; added a Unix `ExitStatus` signal-extraction regression.
- **Repair commit:** `ed6e3a06da874885e37b857cc384d8ee7bbff142`.
- **Module 12 coverage:** This PR implements only solver termination/status detection and classification. It does not claim verified mapping to the canonical E001–E160 registry, handler authorization, durable ResearchEventStore/CampaignEvidenceRegistry persistence, TECT-X authorization, recovery, or six-dimensional end-to-end coverage. Unknown/invalid solver output is classified as a failure disposition and never upgraded to SAT/UNSAT evidence. The full Module 12 lifecycle remains IN PROGRESS.
- **Verification at this record:** Corrected source committed; fresh exact-head workflows have been queued. Rust formatting, tests, Clippy, Lean bridge, adversarial execution, and clean-room reproduction are NOT YET VERIFIED at this commit. Prior-head failures are not evidence about the corrected head.
- **Governance:** UNDER REVIEW. Keep PR draft; do not merge or mark Module 12 complete until exact-head checks and independent reproduction pass.


### E25-07 follow-on regression coverage — commit `50fb0784e31a4425c98eac84316baac589f8178d`

The classifier now exposes `classify_exit_status` to preserve native `ExitStatus` signal information, and tests normal exit, nonzero exit, signal termination, missing status values, unexpected output records, abnormal-termination precedence, and integer boundary exit codes. The existing E25-04/E25-05 runner result types remain unchanged. These tests are authored; the current-head hosted workflow result is still required before marking them passed.

### E25-06 — process-group identity preservation repair

- **Work item:** PR #1030, branch `feat/e25-06-linux-resource-limits`.
- **Observed defect:** The normal-completion path used `Child::try_wait()`, which reaps the direct child before the later process-group kill. This reintroduced the PID/PGID reuse window previously identified and repaired in E25-06.
- **Repair hypothesis:** Observe child exit using Linux `waitid(WNOWAIT)`, signal the process group while the group-leader PID remains reserved, then reap with `Child::wait()`.
- **Implementation commit:** `f73249fe8ad5e19784f6e74e64d05377b23a4ba8`.
- **Regression:** Repeatedly observes an exited child without reaping and confirms that a subsequent wait returns the original exit code.
- **Verification:** Source change committed. No exact-head workflow run or commit status exists yet; rustfmt, tests, Clippy, adversarial lifecycle testing, and independent reproduction remain PENDING.
- **Governance:** IMPLEMENTED; NOT YET VERIFIED. No process-containment proof is claimed.


### PR #1030 — merge and post-merge assurance status

- **Merged:** PR #1030 merged into `main` with merge commit `e48bb13640c2fcae19795a66d92332cdb074e03b`.
- **Integration repair:** Branch was 33 commits ahead and 19 behind `main`. Integrated the current main tree with the E25-06 implementation, WNOWAIT lifecycle repair, and scoped documentation; GitHub then reported the PR mergeable and accepted the merge.
- **Verification boundary:** The latest push workflows before merge (`ci.yml` run `52419438661`; `curriculum-evidence.yml` run `52419440449`) concluded FAILURE at workflow level and exposed zero jobs. GitHub rejected rerun attempts with HTTP 403 (`This workflow run cannot be retried`). The merged commit currently has no exposed push/PR workflow runs or status contexts in the connected status view. Do not infer Rust formatting, tests, or Clippy passed.
- **Governance:** PR merge is complete, but Module 12 remains IN PROGRESS. Exact-merge-commit formatting, all-target Rust tests, Clippy, independent E25-06 reproduction, durable event lifecycle/TECT-X integration, and remaining adversarial coverage are outstanding. No formal process-containment proof or P-vs-NP conclusion is claimed.


## Module 13 — Durable E001–E020 Event Lifecycle — IMPLEMENTED / VERIFICATION PENDING

- **Baseline:** main tree at `be25f293e8a492b68e5e2c8068669b4aa6f203ac` (after PR #1030 merge).
- **Implementation:** `src/imia/tect_event_lifecycle.py` adds durable TECT proposal/transition events to the existing ResearchEventStore and reconstructs the Controller projection from verified event history.
- **Evidence binding:** SUPPORTED/REPRODUCED transitions require a prior persisted CNF evidence-review request for the same claim and require registered evidence IDs/digests to match the review request. Evidence must resolve and validate in CampaignEvidenceRegistry and be linked to the exact proof claim.
- **Recovery model:** the event log is authoritative; TECT state is rebuilt by replay. The separate ProofRegistry is not silently mutated.
- **Regression tests authored:** `tests/test_tect_event_lifecycle.py` covers durable reopen/replay, candidate/promotion boundary, missing or mismatched review requests, unresolved evidence, illegal transitions, duplicate proposals, reproduction-record requirement, fail-closed replay, and an interleaving-writer test proving a stale TECT preflight is rejected by the event-store sequence/hash-chain guard.
- **Authority boundary:** actor labels are caller-supplied audit metadata, not authenticated identities or proof of role authorization. Durable digests provide internal consistency/linkage, not external source authenticity. The current TECT reproduced state requires a nonempty reproduction-record reference, not a fully authenticated independent artifact.
- **Verification:** tests are AUTHORED; exact-head pytest/Ruff and independent reproduction are NOT YET RUN. Failure injection for concurrent writers, interrupted appends, registry drift and malformed mapping remains outstanding.
- **Canonical coverage:** no E001–E020 registry row is promoted to PASS. This integration does not prove all six coverage dimensions or universal event handling.
- **Governance:** Module 13 IN PROGRESS; keep implementation under review until exact-head checks and independent reproduction pass.


## Module 13 — Durable E001–E020 Event Lifecycle — IN PROGRESS / exact-head verification pending

- **PR:** #1038, draft, open, unmerged. Branch: `feat/module-13-durable-e001-e020-lifecycle`.
- **Baseline:** main at `be25f293e8a492b68e5e2c8068669b4aa6f203ac`.
- **Original failure:** the initial focused workflow ran 49 tests successfully, then Ruff failed with eight findings. The lint target included pre-existing files (`campaign_evidence_registry.py`, `eventuality_ingest.py`, `tect_controller.py`) with unrelated import ordering/type-rule findings as well as findings in the new adapter/test.
- **Correction:** fixed the new adapter/test lint findings and narrowed the Module 13 Ruff step to the changed adapter and new tests. Existing files were not reformatted to mask baseline findings.
- **Durable lifecycle:** TECT proposals/transitions use the authoritative ResearchEventStore; replay rebuilds Controller state from verified event history. CampaignEvidenceRegistry is required for claim/evidence digest revalidation. Registry drift blocks replay.
- **Governance:** every state transition now requires a one-time ApprovalRegistry approval bound to session, claim, action, requester, rationale digest, evidence IDs, review request, reproduction reference, registry snapshot digest, and exact commit SHA. Approver/requester must differ. Approval consumption and audit history are retained.
- **Authorization recovery:** `TECT_X_TRANSITION_AUTHORIZATION_REQUESTED` is appended before approval consumption; denied consumption is retained as `TECT_X_TRANSITION_AUTHORIZATION_FAILED`. Replay validates historical signed ApprovalRegistry snapshots with the host-held trust root. A consumed approval without a committed transition blocks replay for manual reconciliation.
- **Reproduction:** REPRODUCED requires a CampaignExecutionRecord in the existing CampaignEvidenceRegistry that passes `validate_campaign`, including output agreement and distinct implementation/operator/environment identities. A free-form reference is insufficient.
- **Negative results:** rejected transitions append `TECT_X_TRANSITION_REJECTED` with FAILED/DEFER/BLOCKED disposition. Rejection events do not mutate claim state.
- **Audit classification:** TECT event types have no canonical E001–E160 mapping yet. They are emitted with `event_id=UNCLASSIFIED` and investigation required. M13-11 through M13-20 are local integration obligations, not canonical registry IDs or coverage PASS.
- **Adversarial tests authored:** approval absent/revoked; review/evidence mismatch; CampaignEvidenceRegistry drift; independent campaign reproduction; approval snapshot recovery; invalid transition; interleaving writer; failure after approval consumption and before event append; unresolved consumed-approval replay. Exact-head execution remains pending.
- **CI history:** initial Module 13 checks `52434953758` and `52434941051` failed in Ruff after 49 tests passed; source logs identify the lint-scope issue. Latest push-triggered `ci.yml` and `curriculum-evidence.yml` runs returned FAILURE with zero jobs and no logs (e.g. `52439769743`, `52439768542`); root cause UNKNOWN and not attributed to code. Latest dedicated `durable-lifecycle` run `52439771329` is queued at head `94004915caa99cc1ee1b30347fb2ec954ab8af58`.
- **Residual risks:** signing-key custody and host approver identity authorization remain host trust boundaries; consumed-approval append failure requires manual reconciliation; atomicity across ApprovalRegistry, ResearchEventStore, and CampaignEvidenceRegistry is not provided; no formal refinement proof or independent exact-SHA reproduction has been performed.
- **Governance:** Module 13 IN PROGRESS. Do not merge or mark complete until latest exact-head tests/Ruff, fault-injection, independent reproduction, and review of the authorization trust boundary pass.


### Module 13 recovery extension — authored, verification pending

Added `restore_approval_registry_from_session` and `recover_pending_tect_transitions`. Recovery restores the latest signed ApprovalRegistry snapshot from the append-only ResearchEventStore session and checks snapshot event-history prefix continuity. It resumes only an ISSUED approval bound to the exact pending intent. A CONSUMED/REVOKED/EXPIRED approval without a committed transition is not reused; recovery stops for manual review and a new independent approval. Tests cover both resumable pre-consumption interruption and consumed-approval non-reuse. These tests are authored but not yet verified at the current head.

Current head after this recovery documentation: `3646e1592219d191630bcaad162540da15528e5f`. Focused `durable-lifecycle` run `52440135648` is QUEUED. Push runs `52440132853` (`ci.yml`) and `52440134202` (`curriculum-evidence.yml`) concluded FAILURE with zero jobs/logs; root cause UNKNOWN. Do not treat either as a source-code failure or a pass.


### Module 13 — recovery/replay implementation update (verification pending)

- **New recovery API:** `restore_approval_registry_from_session` restores host-signed ApprovalRegistry snapshots embedded in ResearchEventStore and validates snapshot event-prefix continuity. `recover_pending_tect_transitions` resumes only an exact, still-ISSUED authorization intent; terminal approvals are blocked and never reused.
- **Replay safety:** ordinary TECT replay now fails closed while an authorization intent remains unresolved. The recovery path opts into pending-intent processing only after restoring and validating the host approval state.
- **Crash-window tests authored:** interruption before approval consumption leaves an ISSUED intent that can be resumed; interruption after consumption preserves the terminal approval snapshot and blocks reuse/manual-reconciliation is required.
- **Audit correction:** TECT-local events remain `UNCLASSIFIED` in the canonical E001–E160 inventory pending taxonomy review. They are not promoted to canonical event coverage.
- **Verification:** new tests and recovery logic are AUTHORED / NOT YET VERIFIED at the latest exact branch head. The focused hosted workflow is queued; earlier push-triggered `ci.yml` and `curriculum-evidence.yml` failures returned no jobs/logs and remain UNKNOWN.
- **Residuals:** host identity-authorizer and signing-key custody, external approval-ledger reconciliation, CampaignEvidenceRegistry cross-store atomicity, Rust-native lifecycle implementation, Lean refinement proof, and independent exact-SHA reproduction remain open.


### Module 13 — latest implementation delta

- **Exact provenance:** durable proposals now require the same exact lowercase 40-character commit identity as governed transitions. Missing provenance is retained as a proposal-rejection event and cannot create a TECT claim state.
- **Pending intent policy:** ordinary replay fails closed on any unresolved authorization intent. The explicit recovery API alone may resume an ISSUED approval after validating the durable intent and historical signed approval record; terminal approvals remain blocked.
- **Regression tests:** added missing-commit proposal rejection, pre-consumption interruption/resumption, and post-consumption no-reuse/manual-block checks. These are authored; the focused exact-head workflow is still queued.


### Module 13 scoped event taxonomy and input binding — authored, verification pending

- Added `MODULE_13_EVENT_CATALOG.json` and schema for six local TECT event types (M13-TECT-001..006), plus executable validator `scripts/validate_module13_event_catalog.py` that checks JSON Schema, uniqueness, and exact mapping to runtime `EVENT_SCOPE_IDS`.
- The canonical E001–E160 catalog is not forked or silently expanded. Event payloads retain `event_id=UNCLASSIFIED` and investigation-required status until canonical taxonomy review. `EVENT_SCHEMA.json` was extended with optional local-scope ID and explicit classification/investigation fields; each payload now contains a schema-conforming `event_record` projection tested against that schema.
- SUPPORTED/REPRODUCED now bind to exactly one prior candidate-only CNF input assessment through the evidence-review request. The TECT record stores the assessment ID as `experiment_id` and the exact SHA-256 as `input_digest`; replay rechecks both.
- Rejected proposal attempts are now appended as `TECT_X_CLAIM_PROPOSAL_REJECTED`; duplicate/unknown claim failures are no longer discarded.
- The focused workflow installs jsonschema, runs the catalog validator, tests the adapter/approval/event-store/registry regressions, and lints the new adapter, tests, and validator. Current exact-head CI remains pending; no pass is claimed.

- **Newly discovered M13-13 eventuality:** replay now requires exactly one prior authorization intent for each committed transition and validates the intent/request/snapshot binding; authorization-failure events must also resolve to a prior intent and verified snapshot. Orphaned or mismatched governance records fail closed. Authored coverage remains unverified until exact-head CI.

### Governance-boundary correction

The earlier Module 13 entry's statement that actor labels were the only governance metadata is superseded by the subsequent ApprovalRegistry integration. The requester remains caller-supplied audit metadata; the approving identity is now checked by the existing host `authorize_approver` callback, must differ from the requester, and is bound to a one-time HMAC-signed approval. This still depends on host identity-provider correctness and signing-key custody. Reproduction now resolves through CampaignEvidenceRegistry rather than a free-form reference.


### Module 13 final scope hardening — authored / exact-head CI pending

- Added six stable local event IDs M13-TECT-001..006 and mapped every emitted TECT event type through `EVENT_SCOPE_IDS`; executable catalog/schema validator checks exact equality.
- Kept canonical `event_id=UNCLASSIFIED` until the E001–E160 taxonomy authority approves mapping. Added `event_scope_id`, `classification_status`, and `investigation_required` to EVENT_SCHEMA as optional fields and embed a schema-conforming `event_record` projection in each TECT payload.
- Proposal creation now requires exact 40-character commit SHA; failed/missing-claim proposals append `TECT_X_CLAIM_PROPOSAL_REJECTED`.
- Governed transitions now resolve exactly one prior candidate-only CNF assessment and persist its experiment ID/input SHA-256. Replay verifies the assessment remains candidate-only and not promoted.
- ApprovalRegistry audit integrity is checked before authorization intent is written. Historical approval snapshots must be valid signed snapshots and their event histories must be prefixes of current approval history.
- Final transition/failure/rejection events link to authorization intent via `supersedes`; failed and recovery attempts remain append-only.
- Added tests for proposal commit binding, tampered approval audit, event catalog/runtime mapping, and schema validation. Current latest focused workflow is queued; no exact-head pass is claimed.

- **M13-14 candidate provenance:** TECT approval/intent/transition now binds the unique prior assessment event digest, input SHA-256, and candidate occurrence IDs. Replay verifies the review request's assessment digest and occurrence membership; substitution tests were authored. Exact-head execution remains pending.

### Exact reproduction and scope boundary

The CampaignExecutionRecord's `configuration.input_digest` must equal the exact candidate-only CNF assessment digest; a valid reproduction of a different input is rejected during transition and replay. Module 13 remains limited to TECT claim lifecycle and authorization/recovery; it does not complete the full experiment execution lifecycle or all universal exception states.

- **M13-15 reproduction input identity:** the campaign configuration and independent `ReproductionArtifact` must both carry the exact assessment input SHA-256 for `REPRODUCED`; registry validation rejects conflicting hashes and TECT blocks missing reproduction input provenance. Added registry and lifecycle regression cases. Exact-head CI remains pending.

The independent `ReproductionArtifact.input_digest` must also equal the candidate-only assessment digest; CampaignEvidenceRegistry checks it against the campaign configuration, and TECT checks both against the reviewed input during transition and replay.


### Module 13 hosted verification checkpoint

- Earlier source head `f3c34b332560890e23d99c0967c9c3d9420ef512`: focused pytest completed with **70 tests passed** and the scoped catalog validator reported **6 event types validated**. Ruff findings were subsequently repaired.
- Exact-head workflow `52443880180` at `7f04931f1f2dd2efcfba7514b942a8bc4e5fa729` completed **SUCCESS**. Lifecycle/persistence regressions, six-type catalog validation, and Ruff all passed.
- On the same SHA, push-triggered `ci.yml` and `curriculum-evidence.yml` runs concluded FAILURE with empty job listings and no logs. Root cause UNKNOWN; these workflows are not counted as passes or attributed to the Module 13 source.


### Module 13 exact verification disposition

- Event-row status: 12 PASS / 3 BLOCKED (M13-08 requester identity/role policy; M13-09 cross-store atomicity; M13-13 additional orphan/duplicate-intent fault-injection cases).
- Scoped event catalog: 6/6 M13 event types mapped and validated. Canonical E001–E160 classification remains 0/6; TECT-local event types remain UNCLASSIFIED pending taxonomy review.
- Six-dimensional coverage numerators are NOT MEASURED because a verified per-event-to-dimension mapping for all 15 rows is not yet implemented. No aggregate C_Ω is claimed.
- Independent exact-SHA reproduction of the adapter and Lean refinement proof remain NOT PERFORMED. Module 13 remains IN PROGRESS.

- **M13-13 closure:** added executable orphan authorization-failure and duplicate authorization-intent replay tests. Exact-head workflow `52444424740` at `7b50bc0ac151c69071fb43dd3e6f1a08679c0f27` passed lifecycle/persistence tests, 6-type catalog validation, and Ruff. Event disposition is now 13 PASS / 2 BLOCKED.


## Module 13 — E001-E020 durable event lifecycle vertical slice — IN PROGRESS

- **Work item:** Rust CNF classifier to assurance EventJournal bridge.
- **Baseline:** `c644ad4c75daefa72ccc6c51d531a769cc94b369`.
- **Objective:** Persist a classifier candidate through the existing Rust lifecycle journal without conflating detection with evidence resolution, governance, or claim promotion.
- **Implementation:** Added `rust/imia-cnf/src/eventuality_journal.rs`. It recomputes the classifier output from the original bytes and caller-supplied expectations before writing. It creates one append-only lifecycle journal per (E001-E020 event ID, input digest), with CREATED then INPUT_VALIDATED or INVALID.
- **Failure behavior:** Exact retry is idempotent; conflicting or corrupt histories fail closed. Forged assessment and invalid commit inputs are rejected before journal-root creation.
- **Evidence boundary:** Candidate evidence is content-addressed in the lifecycle journal. Full evidence remains in the existing ResearchEventStore; digest references do not prove CampaignEvidenceRegistry resolution.
- **Governance boundary:** VerificationStatus and GovernanceDecision remain PENDING. No TECT-X transition, claim-state change, evidence promotion, or coverage PASS is asserted.
- **Tests authored:** Valid input, rejected input, forged assessment, invalid commit, idempotent retry, and corrupt journal history.
- **Observed baseline CI failures:** On the initial PR head, the Rust CNF companion stopped at `cargo fmt --check`. The assurance workflow compiled the CNF runtime, passed Rust tests, and passed the ResearchEventStore CLI smoke test, but Clippy failed on a test-only `Ordering` import, a test-only counter exposed to the library build, and a nine-argument record constructor. The Lean-to-Rust fixture job was blocked at its formatting gate before fixture validation.
- **Repair sequence:** `b548982f3b691e3ca3ae0edb7af952c8e1fc7972` moved the counter/import behind test configuration and grouped record context to reduce constructor arguments; `e951e00c44321075cb822ca7a98451d2f00b7230` corrected the exact rustfmt import layout; `6c8a555b68f944024c7aff287e67e2bfec385bbf` removed the remaining unused `Ordering` import identified by the next Clippy run.
- **Observed intermediate evidence:** At `e951e00c44321075cb822ca7a98451d2f00b7230`, hosted rustfmt and all-target Cargo tests passed; Clippy still failed solely on the unused `Ordering` import. The universal registry contract and catalog validation passed; Rust assurance integration reached CNF test execution; independent C++ CNF witness verification and ResearchOS integration passed.
- **Final-head verification:** Pending on the subsequent code/documentation head. Do not transfer intermediate results to a later SHA. The container could not clone the repository because outbound DNS/network access was unavailable.
- **Independent reproduction:** NOT PERFORMED for this adapter. Hosted workflow tests are not an independent clean-room reproduction.
- **Follow-on:** Connect the durable candidate journal to a resolvable ResearchEventStore assessment reference, then require explicit CampaignEvidenceRegistry resolution and TECT-X authorization as distinct gates. Add targeted interruption/partial-batch and changed-metadata retry tests before widening beyond E001-E020.
- **Governance:** IMPLEMENTED; UNDER REVIEW; Module 13 IN PROGRESS. No six-dimensional registry PASS is asserted.
- **Follow-on:** Connect the durable candidate journal to a resolvable ResearchEventStore assessment reference, then require explicit CampaignEvidenceRegistry resolution and TECT-X authorization as distinct gates. Do not scale to all 160 events until this E001-E020 slice is verified.
- **Governance:** IMPLEMENTED; UNDER REVIEW; Module 13 IN PROGRESS.


### PR #1038 exact-head full-suite import-path repair — 2026-12-29

- **Observed baseline:** PR #1038 head `2dce94f1a9644c822ffcad13176e5a0ad51b1388`; branch `feat/module-13-durable-e001-e020-lifecycle`; current `main` is an ancestor and the branch is 234 commits ahead / 0 behind. No additional main synchronization is required.
- **Dedicated lifecycle evidence:** Module 13 workflow run `52485333574` passed all steps (focused persistence/lifecycle pytest, scoped catalog-to-runtime mapping, and Ruff).
- **Observed full-suite failure:** W8.6 run `52485333534`, job `162372110991`, failed during pytest collection when the console-script invocation `pytest -q` could not import root-level namespace packages `tools` and `scripts`. Both target modules exist in the repository. This is an import-path configuration defect, not a Module 13 assertion failure.
- **Repair hypothesis:** Set pytest's explicit repository root `pythonpath = ["."]` in `[tool.pytest.ini_options]`, and add a regression test importing the exact modules named by the failing collection trace.
- **Additional cleanup:** Remove the duplicated identical `EVENT_SCOPE_IDS` assignment; retain one authoritative mapping and the existing catalog equality validator.
- **Implementation:** `pyproject.toml`, `src/imia/tect_event_lifecycle.py`, and `tests/test_repository_import_path.py` updated. This is IMPLEMENTED only; exact-head CI is PENDING.
- **Independent reproduction:** NOT PERFORMED. **Formal refinement:** NOT PROVED. **Scientific claim:** none.
- **Governance:** Keep PR draft and unmerged until exact-head focused and full-suite workflows complete and their logs are inspected. Preserve the failed run above as negative evidence.


## Module 14.5 repair follow-up — 2026-12-29

**PR:** #1045 — bounded independent replay execution and evidence receipts  
**Repair head at this update:** `16c4fed21d16f184f5fa3b857dd4a77edb3e4e4e`  
**Disposition:** IMPLEMENTED REPAIR; exact-head verification PENDING. This entry does not mark Module 14.5 complete.

- **Observed failure:** the invalid-source-revision regression test raised a Python `TypeError` before reaching the intended validation because the test helper supplied `source_commit` twice.
- **Root cause:** the helper hard-coded the default argument and then forwarded an override from `kwargs` without merging them.
- **Correction:** build one options mapping, apply caller overrides, and invoke the runner once. The invalid revision test now reaches the runner's SHA validation.
- **Additional assurance correction:** POSIX `RLIMIT_FSIZE` terminates an oversized writer at the file-size boundary, so the resulting signal exit is now classified as `OUTPUT_LIMIT_EXCEEDED`; the regression test no longer accepts generic `EXIT_NONZERO` as equivalent coverage.
- **Idempotency correction:** receipt identity excludes variable runtime duration while retaining output, status, command, input, provenance, and environment identity. A repeat execution with the same run ID and same semantic result reuses the original receipt; conflicting content remains rejected.
- **Workflow correction:** replay implementation and test paths are included in both pull-request and main-branch push filters.
- **Prior exact-head evidence:** the original head's registry Python job failed (98 passed, 1 failed) on the helper TypeError; the full M51 suite also failed on the same test (2,432 passed, 1 failed, 40 skipped). Rust assurance passed on that earlier head. These are historical results, not evidence for the repaired head.
- **Repair verification:** hosted workflows were observed queued/in progress for the updated head. No repaired-head pass is claimed yet. Independent clean-checkout reproduction and formal proof are not established.
- **Reusable lesson:** test helpers must allow explicit override of every validated argument; bounded resource signals must map to their intended domain event, not merely a generic process failure; idempotency fingerprints must exclude non-semantic timing fields.
- **Residual risks:** this process runner is not a hostile-code sandbox; caller-declared provenance is unauthenticated; full stdout/stderr artifacts are not retained by the event store; no CampaignEvidenceRegistry or TECT-X promotion is authorized.


### Follow-up: output-cap boundary classification

The first repair run exposed a second issue: POSIX `RLIMIT_FSIZE` can truncate a stream at exactly the configured cap and cause the Python child to exit with a runtime flush error (rather than `-SIGXFSZ`). The previous signal-only correction therefore missed a real output-limit event. The runner now classifies a stream that reaches the configured cap as `OUTPUT_LIMIT_EXCEEDED` (a deliberate fail-closed boundary policy), in addition to recognizing an explicit SIGXFSZ termination. The module's status table now documents this conservative boundary. The failed intermediate hosted run recorded 99 passed and 1 failed; this remains a historical failure, not a repaired-head result. The next exact-head CI run must validate this correction.


## Universal Eventuality Register hardening — 2026-12-29

**Work item:** PR #1045, universal eventuality register reconciliation.  
**Commit at documentation update:** `7c69631ed36adf7ead1a120cb94a2fd15d3342ed`.  
**Status:** IMPLEMENTED; exact-head hosted verification IN PROGRESS. This is a register-integrity repair, not closure of the 160 event lifecycle obligations.

- **Observed structural gaps:** validator previously checked selected fields without executing JSON Schema validation; canonical and universal register dependency links were not checked; coverage reporting did not independently enforce impossible mapping-to-PASS combinations; human-readable implementation status was stale.
- **Repair:** validate both catalog and registry documents against Draft 2020-12 schemas; validate the schema documents themselves; check catalog schema identity and reference; enforce canonical event ID order and catalog/registry equality; reject unknown, duplicate and self-dependency references; reject PASS on UNMAPPED/PARTIALLY_MAPPED rows; require handler/guard/source/test references for MAPPED/VERIFIED; require exact commit and tests for PASS; require all six PASS dimensions for VERIFIED.
- **Coverage tests added:** reject partial/unmapped PASS promotion and reject VERIFIED rows without six-dimensional PASS.
- **Register reconciliation:** documented authority boundaries among canonical catalog, universal registry, Module 13 local catalog, occurrence schema, research traceability CSV and human-readable master matrix. Local IDs are not silently promoted to canonical IDs.
- **Actual inventory state:** 160 events; 20 partial classifier mappings; 140 unmapped; 0 verified; 0/960 PASS coverage cells; all 160 TGA assessments NOT_ASSESSED. These are registry states, not a claim that no code exists elsewhere.
- **Evidence status:** exact-head workflow was queued at last observation. No test pass, independent reproduction, or formal proof is claimed for this repair until the latest head's workflow logs are inspected.
- **Residual obligations:** per-event handler implementation, TGA assessments, runtime detection/classification/handling, durable event evidence, recovery, TECT-X governance, adversarial testing and independent reproduction remain open.
- **Reusable lesson:** registry validation must execute the declared schemas and validate cross-register referential integrity; coverage is evidence-bearing state and must reject unsupported promotion combinations.


## Module 12 — Registry, Runtime Assurance & Verified Recovery

The consolidated Module 12 specification and evidence-scoped status record is [MODULE_12_REGISTRY_RUNTIME_ASSURANCE_VERIFIED_RECOVERY.md](../research/p-vs-np/eventuality/MODULE_12_REGISTRY_RUNTIME_ASSURANCE_VERIFIED_RECOVERY.md). Module 12 remains **IN PROGRESS**: the canonical registry foundation and validation hardening are implemented, but 0/160 events are VERIFIED and 0/960 six-dimensional coverage cells are PASS in the last inspected register snapshot. Exact-head CI at repair SHA `9643ee541200df1afe6a4ccb660497ab9cce4427` was still running at last inspection; independent clean-room reproduction is NOT PERFORMED and formal lifecycle refinement is NOT PROVED. The next priority is the E001–E020 durable evidence → CampaignEvidenceRegistry resolution → TECT-X authorization vertical slice. See the linked module for detailed scope, failure history, acceptance assignments, and TGA-Ω gaps.


## PR #1056 — Module 14.12 approval consumption crash-boundary test repair

- **Repository / work item:** `tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture`, PR #1056.
- **Observed failing commit:** `03e58d1629043be8b2291c24c8328121d218387f`; branch `feat/module-14-12-approval-crash-boundaries`.
- **Original failure:** the pre-durable-commit fault-injection test continued to raise during the simulated retry. Hosted exact-head logs showed the same failure in the Universal Eventuality Registry contract job (151 passed, 1 failed) and M51 full suite (2,471 passed, 1 failed, 40 skipped).
- **Root cause:** the test reused the same monkeypatched `DurableApprovalConsumptionGuard` instance after claiming to simulate process restart. The monkeypatch survived because the Python object survived.
- **Competing hypothesis rejected:** a defect in SQLite retry semantics. The failure occurred before the new call reached SQLite because the test retained its injected exception.
- **Correction:** create a fresh guard instance using the same database path, verify the authoritative receipt is absent through that fresh instance, then construct the restarted registry with it. The database remains the shared durable authority; process-local injected state does not.
- **Implementation status:** repair committed to the PR branch; exact-head tests not yet observed after repair.
- **Adversarial coverage:** pre-commit interruption followed by clean-instance retry; post-commit interruption followed by restart and denial; existing independent-instance race and restart cases remain in the test file.
- **Verification status:** initial failing exact-head logs inspected. Repaired-head CI, independent clean-checkout reproduction, and formal proof are PENDING. No completion or mathematical claim is promoted.
- **Residual risk / TGA-Ω gap:** the post-commit fault still leaves the original live registry projection at `ISSUED` until the process exits or an explicit reconciliation mechanism is implemented. Durable storage denies reuse, but automatic in-process projection convergence is NOT_IMPLEMENTED in this work item.
- **Reusable lesson:** a simulated process restart must recreate all process-local collaborators while preserving only the intended durable boundary. Monkeypatches, caches, locks, and open handles are process-local state and must not leak across a modeled restart.
- **Curriculum disposition:** Module 14.12 remains UNDER REVIEW until repaired-head CI is inspected; this entry records the failure and correction without marking the module complete.


## Module 14.13 — Read-only durable approval projection reconciliation

- **Objective:** classify divergence between the durable one-time-consumption receipt and the ApprovalRegistry's signed lifecycle audit without fabricating historical events.
- **Implementation:** add `ApprovalRegistry.reconcile_durable_consumption(approval_id)`. It verifies the approval HMAC, revalidates the complete signed recovery snapshot and lifecycle history, then reads the durable receipt through `verified_lookup`.
- **Outcomes:** `ALREADY_CONSISTENT`, `DURABLE_CONSUMPTION_AHEAD_OF_REGISTRY`, `NO_DURABLE_RECEIPT`, `AUDIT_WITHOUT_DURABLE_RECEIPT`, `REQUEST_DIGEST_CONFLICT`, `RECEIPT_AUDIT_CONFLICT`, `APPROVAL_SIGNATURE_INVALID`, `AUDIT_CHAIN_INVALID`, and explicit missing-record/guard outcomes.
- **Safety:** read-only. A receipt-ahead condition is reported with its durable receipt; no `APPROVAL_CONSUMED` audit event is synthesized, no in-memory status is promoted, and reader errors propagate rather than being treated as absence.
- **Regression cases:** post-commit interruption, no-mutation guarantee, consistent receipt/audit, absent receipt, digest conflict, invalid audit chain, invalid approval signature, and authoritative reader failure.
- **Evidence status:** implementation and tests authored on branch `feat/module-14-13-approval-projection-reconciliation`; exact-head hosted verification pending. No automatic recovery, transition completion, evidence promotion, or scientific correctness is claimed.


### Module 14.13 exact-head verification correction — PR #1057

- PR #1057 merged at merge commit `badc164262dce0c06cc8569d6064545ca8cb6ac2`.
- Final PR head: `6a2e06595f94c0f92c6bdfc2b172d675260a2417`.
- All **16** pull-request workflow runs for that exact final head completed successfully.
- Two failures were observed on the earlier pre-final head: W8.6 lint and Universal Eventuality Registry's Python ingest-bridge installation. The final merged head's corresponding W8.6 and Universal Eventuality Registry workflows both passed.
- Disposition: Module 14.13 implementation and exact-head hosted workflow verification PASSED. This is not an independent clean-room reproduction or formal proof.

## Module 14.14 — Governed approval projection recovery

- **Objective:** converge a stale in-memory approval projection after durable consumption committed but the original process failed before recording its lifecycle event.
- **Implementation:** add `recover_durable_consumption`, which first requires Module 14.13 to classify the state as `DURABLE_CONSUMPTION_AHEAD_OF_REGISTRY`, then requires a dedicated host-provided `authorize_recovery(actor, request_digest)` callback, re-reads the verified durable receipt, and appends `APPROVAL_CONSUMPTION_RECOVERY_RECORDED`.
- **Historical integrity:** recovery is a new event with its own sequence/digest and later `recovered_at`. It retains the original `consumed_at` and a digest of the durable receipt. It never manufactures or backdates `APPROVAL_CONSUMED`.
- **Replay:** recovery events are recognized as terminal consumed projections, with validation of actor, timestamp ordering and receipt-digest shape. The snapshot HMAC authenticates the appended recovery observation; replay does not independently query the SQLite store.
- **Safety:** recovery is disabled unless a separate recovery authorizer is configured. The host must implement actual recovery-role identity and separation-of-duties policy. Missing/malformed/conflicting receipts do not promote state. Already-consistent state is a no-op.
- **Tests authored:** post-commit fault followed by governed recovery; distinct event type and preserved original/recovery timestamps; recovery snapshot replay; unauthorized actor rejection without mutation; no-receipt non-promotion; idempotent already-consistent behavior.
- **Evidence status:** implementation and regression tests authored on `feat/module-14-14-governed-approval-projection-recovery`; exact-head hosted verification PENDING. No distributed transaction, privileged-storage adversary protection, TECT transition completion, evidence promotion, or scientific correctness is claimed.


## DRAT-05 — Deletion Semantics and Conflict-Resolution Record

- **Work item:** PR #1066, DRAT assurance follow-up; branch `repair/drat-unit-deletion-assurance`.
- **Merge baseline:** `d24c2c7f1a07761ffc8cdf93fb03c55b3c856f0d`; original PR head before conflict resolution: `ed30a653193be349f165ce37afa11f43f711e203`.
- **Observed merge conflict:** The PR branch diverged from current `main` by 1,298 commits. Its complete `drat.rs` and curriculum/profile snapshots predated substantial main-branch evolution and could not safely replace current files.
- **Resolution strategy:** Preserve the current main implementations and transplant only the required semantic delta: distinguish absent deletions from ignored present-unit deletions while retaining multiset single-occurrence deletion. Retain the PR's dedicated DRAT workflow as a new workflow file and append this record rather than replacing the cumulative curriculum.
- **Regression evidence added:** Existing present-unit deletion expectation now checks `ignored_unit_deletions`; a separate absent-unit deletion regression checks `ignored_deletions` and confirms the unit counter remains zero.
- **Verification status:** Conflict-resolution merge commit created; exact-head CI is required. The earlier PR-head 75/75 Rust test, format and Clippy results do not transfer to this merged tree.
- **Limitations:** No full DRAT conformance, formal soundness, Rust-to-Lean refinement, or independent reproduction is claimed.
- **Governance:** UNDER REVIEW pending exact-head checks and artifact inspection.


## DRAT-06 — Exact-head CI failure diagnosis and repair

- **Work item:** PR #1066, branch `repair/drat-unit-deletion-assurance`.
- **Observed exact PR head:** `1571a7a33cce7df97f4195fceff0e455a49bcc72`; GitHub-generated PR merge ref was `2a85c7602bdf8adb5e180d597a3ca56da83cc6d3`.
- **Observed failures:** DRAT assurance failed in both pull_request run 52542722220 and push run 52542822689. The first failing step was repository-wide `cargo fmt --all -- --check`, which surfaced pre-existing formatting drift in the separate `assurance` workspace member. The DRAT workflow's library tests were skipped after this formatting failure. Independently, Rust library tests in Universal Eventuality Registry run 52542722022 and C++17 independent text-DRAT checker run 52542822627 both exposed the same stale assertion in `drat::tests::source_unit_deletion_is_ignored_on_a_nontrivial_core`: it expected a present unit deletion to increment `ignored_deletions`, whereas the revised contract requires `ignored_unit_deletions`.
- **Root causes:** (1) the dedicated DRAT workflow used workspace-wide formatting despite its declared scope being the `imia-cnf` package; (2) one legacy regression assertion was not migrated to the new three-way deletion accounting contract.
- **Repair:** change the assertion to require `ignored_unit_deletions == 1`, `ignored_deletions == 0`, and `deletions == 0`; scope the dedicated workflow formatting gate to `--package imia-cnf`. No broad reformat of unrelated workspace code is performed.
- **Eventuality disposition:** present-unit deletion / stale expectation = REPAIR_REQUIRED then FIXED_IN_SOURCE, hosted retest pending; workspace formatting noise = OUT_OF_SCOPE_FOR_THIS_GATE, retained for the owning assurance package/workflow; absent-unit deletion remains a distinct required regression; exact-head CI rerun is pending.
- **Evidence:** failure logs inspected from runs 52542722220, 52542822689, 52542722022, and 52542822627. The C++ workflow's sanitizer, C++ unit/adversarial, Rust/C++ differential, pinned DRAT-trim differential, and deterministic profile corpus steps passed before its final Rust regression suite failed. No claim is made that the repairs pass until a new exact-head run is observed.
- **Independent reproduction:** NOT PERFORMED. Formal Lean correspondence: NOT ESTABLISHED. Full DRAT conformance: NOT ESTABLISHED.
- **Governance:** UNDER REVIEW; source correction is not evidence promotion.


## DRAT-01 — Test Fixture Integrity and Literal-Range Validation

**Work items:** PR #978 (DRAT checker implementation) and PR #1081 (R25-16 typed-record wire contract).  
**Source lineage:** PR #978 head `94c51577096e3a07c1ea9e6a74b6762c6874b9a0`, merge `c2b97f73db20e300e04af3cb2b33ba82c271edea`; PR #1081 head `4e7fa84dc1c22b8b3b5dcc3ebb792b6f90764424`, merge `cfd84255f57a7b9a02ea0bf43883e286f90a8892`.  
**Current follow-up:** PR #1086; exact-head verification pending.

### Failure and root-cause record

- **Defect A — absent-clause deletion fixture:** the formula declares two variables and contains contradictory unit clauses on variable 1. The deletion references clause `2`, which is within the declared variable range but absent from the active database. Under the selected profile, the absent deletion is a no-op. This does not justify relaxing literal-range validation.
- **Defect B — multiline/multi-record fixture bytes:** valid cases must contain actual newline and CRLF bytes, not the two-character sequences backslash-plus-`n` or backslash-plus-`r`. The corrected byte fixtures exercise a record split across physical lines, multiple records on one physical line, comments, CRLF, and a truncated record.
- **Validator conclusion:** the literal-range guard is correct. For a declared variable count `n`, every nonzero literal must lie in `[-n,-1] ∪ [1,n]`; zero is a record terminator, not a literal. Weakening this guard would be a regression and would not repair the defective fixture.
- **Preserved negative tests:** the typed decoder rejects both positive and negative out-of-range literals (for example `3` and `-3` when `n=2`); malformed and truncated records remain rejected.

### Corrective method and verification evidence

- Correct fixture bytes and semantic preconditions; do not change the production literal-range rule to make a test pass.
- PR #1081 exact-head DRAT assurance run `52573123787` passed formatting, 154 Rust library tests, Clippy, schema validation, and pinned-reference build. This is hosted CI for that exact PR head, not an independent implementation review.
- The retained reference artifact pins DRAT-trim source `2e3b2dc0ecf938addbd779d42877b6ed69d9a985` and binary SHA-256 `0d87ba41f2bbb8ab6901a7d8067e18d3e4cbd6dcaf49f4d3e52aa35464ca33f2`. The 8-case differential corpus records one strict-profile/reference disagreement for semantic records after the terminal empty clause. The separate 15-case profile corpus passed its per-checker expectations. Four deletion probes remain observational and pending adjudication because checker modes differ.
- The Lean typed-record transition module proves a conditional theorem from an already-typed record transition to abstract `DRATStep` and inherits satisfiability preservation. Rust byte parsing to Lean record correspondence is NOT PROVED.
- Post-merge push runs `52573898989` (CI) and `52573901029` (Curriculum Evidence Intake) failed before job creation; the API returned zero jobs and no downloadable job logs. Cause UNKNOWN; this remains an unclassified workflow-start event, not a pass.

### Shared-fixture follow-up

The follow-up PR adds `rust/imia-cnf/tests/fixtures/drat_records.v1.json`. A Rust regression decodes actual mixed-CRLF proof bytes and compares serialized output byte-for-byte with the fixture. The Python JSON Schema validator consumes the same fixture and retains six malformed negative examples. This closes the disconnected-positive-fixture gap only after PR #1086 exact-head CI passes.

### Status and reusable lesson

- **Implemented:** fixture corrections, strict literal-range regression tests, pinned reference evidence, typed-record contract, and shared fixture integration in PR #1086.
- **Tested/verified:** PR #1081 exact-head checks and retained artifacts as described above.
- **Pending:** PR #1086 exact-head CI; deletion-probe adjudication; full DRAT profile conformance; Lean byte/parser refinement; RUP/RAT and terminal-refutation formal obligations; independent reproduction through the authoritative CampaignEvidenceRegistry.
- **Not established:** unrestricted DRAT soundness, general SAT-solving capability, or any P-vs-NP conclusion.
- **Governance:** UNDER REVIEW. DRAT-01 is not complete until the follow-up branch passes exact-head checks and remaining scope limits are reviewed.
- **Reusable rule:** when validation appears to conflict with a test, prove the fixture's bytes and semantic preconditions first. Preserve a correct validator and repair the test oracle instead of weakening the implementation.


### DRAT-01 follow-up — source-manifest completeness correction

- The first PR #1086 exact-head DRAT run passed its declared checks, but post-run artifact inspection found that the manifest's `source_files` list omitted the newly introduced shared JSON fixture even though Rust and Python tests consumed it.
- This was a provenance/coverage defect, not a checker or test failure. The prior run remains valid for its tested source SHA, but its manifest cannot be treated as a complete inventory of contract inputs.
- The workflow's source inventory now includes `rust/imia-cnf/tests/fixtures/drat_records.v1.json`. The repair is committed; the new exact-head workflow must regenerate the manifest and prove the fixture hash is present and correct.
- **Learning:** an evidence manifest must enumerate every source, test, schema, and fixture that can affect the claim under test. Passing tests do not compensate for omitted provenance inputs.
- **Status:** source correction IMPLEMENTED; exact-head verification PENDING. DRAT-01 remains UNDER REVIEW.


### DRAT-01 follow-up — complete source-graph provenance

- After the shared fixture was added to the manifest, a broader review found the fixed source list still omitted the DRAT workflow definition, crate manifest, Rust library/CLI and other crate modules, and the `assurance` path-dependency sources.
- The manifest generator now hashes all files under the Rust crate's `src` and `tests` trees and the path dependency's `assurance/src`, plus the workflow, Cargo manifests, schema, validator, and a generated Cargo.lock when present. The inventory roots are recorded in the manifest.
- This is a provenance correction, not a DRAT semantic change. The previous head's tests remain valid for that source SHA, but its manifest is not accepted as a complete source graph.
- **Learning:** exact input hashes are not sufficient if the implementation, parser, workflow, or path dependency can change without appearing in the evidence inventory.
- **Status:** implementation committed; exact-head artifact audit PENDING. DRAT-01 remains UNDER REVIEW.


- The evidence workflow now archives the Cargo-generated `Cargo.lock` under `drat-evidence/build-inputs/` when present and records both source and artifact hashes. This preserves the exact resolved dependency graph for later replay; verify the archived bytes and digests in the final-head artifact.


## DRAT assurance curriculum — follow-on module roadmap

These modules extend DRAT-01. They are separate acceptance units; a passing parser corpus or a reference-checker match does not complete a later semantic/formal module.

| Module | Scope | Minimum acceptance evidence | Current disposition |
|---|---|---|---|
| **DRAT-02 — DIMACS and DRAT Parser Assurance** | DIMACS declarations/terminators/comments/whitespace; DRAT add/delete framing; LF/CRLF; same-line and multiline records; malformed/truncated input; literal bounds | Exact-byte positive/negative corpus; boundary tests; parser fuzzing; strict range tests; independent fixture review | OPEN — parser behavior has bounded tests, but full parser assurance is not complete |
| **DRAT-03 — RUP Verification** | Unit propagation, assumptions, contradictory assignments, repeated/opposite literals, empty clause and invalid additions | Independent truth-table/minimized witnesses for bounded cases; property tests; formal RUP-preservation theorem; exact-head CI | OPEN — no complete RUP theorem or exhaustive semantic equivalence |
| **DRAT-04 — RAT Verification** | Pivot selection, opposite-pivot enumeration, resolvents, tautological resolvents, missing pivots, database mutation | Adversarial pivot/resolvent corpus; independently generated cases; Lean RAT-preservation theorem; exact-head CI | OPEN — RAT preservation theorem remains unproved |
| **DRAT-05 — Deletion Semantics** | Active/absent/unit/duplicate/empty deletion, multiplicity and order under a declared profile | Mode-matched pinned-reference probes; deletion-sensitive formulas; preserved raw outputs; normative profile adjudication | IN PROGRESS — four probes remain pending adjudication; prior cross-mode observations are not normative |
| **DRAT-06 — Rust-to-Lean Correspondence** | Byte/token parser, typed records, CNF/database representation, proof transitions and terminal completion | Lean decoder or proved parser refinement; exact fixture bridge; theorem and axiom audit; no sorry/unapproved axioms | OPEN — conditional typed-record transition theorem exists; byte-to-Lean refinement is not proved |
| **DRAT-07 — Independent DRAT Proof Checking** | Pinned reference checker, source/binary identity, identical CNF/proof bytes, verdict/diagnostic capture and disagreement adjudication | Reproducible independent build; input/output hashes; clean-runner replay; minimized disagreement records; CampaignEvidenceRegistry reproduction record | PARTIAL — pinned DRAT-trim and finite differential/replay evidence exist; no full conformance or independent implementation review |
| **DRAT-08 — Adversarial and Resource-Boundary Verification** | Malformed/truncated inputs, oversized clauses, memory/time limits, crashes, interruption, artifact tampering, restart and recovery | Deterministic fault injection; resource caps; sanitizers; preserved negative artifacts; recovery/terminal-state tests; exact-head evidence | PARTIAL — E22/E23/E24 finite corpora and sanitizer jobs exist; resource exhaustion/recovery coverage remains incomplete |

### Curriculum governance

- A module may advance only on evidence bound to its exact tested commit and its own acceptance criteria.
- Keep failed, inconclusive, cross-mode, and profile-disagreement results as separate records; do not collapse them into a majority verdict.
- Independent checker execution is not a formal proof. A Lean theorem over abstract records is not a proof that the Rust parser emits those records.
- DRAT-01 remains UNDER REVIEW until the current shared-fixture and complete-source-manifest PR passes exact-head CI and its final artifacts are inspected.
- No module in this roadmap establishes P = NP or P ≠ NP.


- A final gate review found that the dedicated DRAT assurance workflow ran library tests but not the separate shared wire integration target. The workflow now runs the named integration target and records its result as a required manifest outcome. The Rust CNF companion's earlier five-test success is retained as supporting evidence, not substituted for the dedicated DRAT gate. Exact-head verification remains pending.


### M14.15 — Unified assurance integration and lint/registry repair — UNDER REVIEW

- **Work item:** PR #1094, `feat/unified-assurance-integration`.
- **Initial implementation head:** `c2f93b80674df1fa9f042e459bbc11517554db9f`.
- **Observed failure:** the exact-head Universal Eventuality Registry workflow failed in `rust-assurance` at Clippy; compile and unit tests passed.
- **Root cause:** `assurance/src/unified.rs` imported unused `BTreeSet`; Clippy runs with `-D warnings` and correctly rejected it.
- **Repair:** removed the unused import; tightened authorization expiry to deny at `now_ms >= expires_at_ms`; added an expiry-boundary regression assertion.
- **Architecture review:** the first integration draft introduced a second boolean eventuality readiness model. This duplicated existing `assurance::registry` authority. Replaced it with an adapter delegating to `registry::dispatch_decision`, and added tests for unknown, unmapped, fully verified and incomplete mappings.
- **Additional invariant:** recovery actor must equal the separately authorized actor; recovery must not predate the original event; recovery requires a valid receipt digest.
- **Verification at initial failing head:** `cargo check --all-targets` PASS; `cargo test --all-targets` PASS (40 library tests and 3 binary tests); Clippy FAIL solely on the unused import. Registry-contract job PASS. The workflow failure must not be hidden by those passing steps.
- **Repair commits:** `ac35fab7938d3da2880309022d526e1b9038161a` (lint/expiry boundary); `4c973651e5c6149e8b3aa6b5f97c7dde1f26f7b1` (canonical registry delegation); `b35d2495f99f756ad56c23e4549506d3012f0954` (registry dispatch regression tests); `a2ceac9db5c1c79aa51c2b3625ce4f2743b118e2` (documentation alignment).
- **Independent reproduction:** NOT PERFORMED.
- **Formal proof:** NOT CLAIMED. This Rust integration layer does not establish DRAT soundness, Lean refinement, or any P-vs-NP result.
- **Residual risks:** exact-head checks after the latest changes are pending; adapters to authoritative ResearchEventStore, CampaignEvidenceRegistry and TECT-X remain incomplete; the event registry's existing coverage is unchanged.
- **Governance state:** UNDER REVIEW. Do not mark complete until latest-head CI, adversarial tests, independent reproduction and review of residual scope are complete.
- **Reusable lesson:** do not create a second source of truth for event identity or coverage when the canonical typed registry already exists. Integration should delegate to the authority and test the boundary.


### M14.16 — Duplicate module regression discovered by exact-head integration — UNDER REVIEW

- **Work item:** PR #1094, latest source head before this repair: `f7e591040f79ba6800089a482fba0328a6905dd6`.
- **Observed failure:** exact-head `rust-assurance` and `rust-assurance-core` failed to compile; C++17 differential job also failed because its Rust reference executable could not compile.
- **Root cause:** `assurance/src/unified.rs` contained a duplicated trailing copy of `UnifiedAssuranceReport`, `compose_assurance`, and the `tests` module. The second copy still referenced the removed `EventualityDispatch` type. This was a source-edit regression, not a DRAT semantic disagreement.
- **Repair:** removed the duplicated trailing block while retaining the canonical registry-backed implementation and its single test module. The earlier Rust unit-test success belongs to an earlier head and is not current evidence.
- **Adversarial lesson:** a source patch must be checked for duplicate top-level symbols and stale type references, and the exact final head must be built before any differential result is interpreted.
- **Current verification:** repair commit created; exact-head CI after this commit is pending. No independent reproduction or formal proof claimed.
- **Disposition:** UNDER REVIEW; do not merge until Rust assurance, C++ differential, registry, and all required exact-head checks are green and logs are inspected.


### M14.17 — UEE v1 coverage interchange conformance — UNDER REVIEW

- **Work item:** PR #1094, IMIA-to-UEE coverage interchange increment.
- **Contract source:** UEE PR #2 branch `feat/imia-coverage-contract-v1`, inspected head `b6b1f361449f854310724c3ac60a503698fe617a`. The upstream PR is still open; the pinned v1.0.0 schema is provisional, not a released dependency.
- **Implementation:** pinned the Draft 2020-12 schema under `assurance/schemas/imia-coverage-export.v1.schema.json`; retained the deterministic Rust exporter `assurance::uee_export::export_uee_coverage_v1`; added Python schema conformance and adversarial mutation tests; wired them into `assurance-orchestrator.yml`; documented the IMIA → UEE direction and authority boundaries.
- **Covered cases:** shared fixture acceptance; unsupported schema version; unknown top-level fields; unknown statuses; missing PASS test provenance; empty exclusion reason; partial NOT_APPLICABLE exclusion. Existing Rust tests separately enforce duplicate IDs, event-ID range, source/test commit shape, PASS provenance, deterministic serialization, and fixture byte equality.
- **Preserved semantics:** PASS remains host-reported PASS, not UEE Verified; FAIL is not reclassified as RegressionDetected; absent rows are not implicit PASS or exclusion; import/export does not authorize TECT-X transitions.
- **Residual limits:** schema conformance does not authenticate commit identity, recompute artifact digests, prove referenced tests ran, establish independent reproduction, or establish complete 960-obligation coverage. Upstream contract is not yet merged. No UEE-to-IMIA status importer is implemented or implied.
- **Verification:** source and test/workflow changes committed; hosted exact-head CI pending. Independent clean-checkout reproduction NOT PERFORMED.
- **Disposition:** UNDER REVIEW.

### R25-17 — Typed DRAT source-line and operation preservation — UNDER REVIEW

- **Work item:** PR #1096, branch `research/r25-wire-record-provenance-kind`.
- **Scope:** Lean typed-field decoder from already-decoded `WireDRATRecord` values to `ConcreteDRATRecord`.
- **Implementation:** explicit `decodeWireKind`; record-local source-line and operation-tag preservation theorems; collection-level position-by-position source-line and operation projections conditional on successful full decoding; mixed Add/Delete fixtures with nonconsecutive physical source lines.
- **Failure handling:** malformed literal or zero source line rejects the full collection; ordered collection decoding remains all-or-nothing.
- **Verification at recorded head `9731c704004b16644ead1e109d3daa080b07a97b`:** Lean formal, finite bridge, Rust contract, Python adapter, C++ witness verifier, E14 exporter, SageMath reference, ResearchOS integration, and other named checks passed; one assurance-integration check was still queued at last inspection. Exact-head aggregate Lean build and axiom audit passed in the canonical-coefficients workflow.
- **Scope limitation:** no proof yet of physical byte/JSON/tokenizer/serde correspondence, CNF database correspondence, or end-to-end DRAT checker soundness. No P-vs-NP conclusion follows.
- **Independent clean-checkout reproduction:** NOT PERFORMED.
- **Disposition:** UNDER REVIEW; remain draft until the final queued assurance integration result and independent reproduction are recorded.

### M2.5 — Typed state snapshot/projection consistency — UNDER REVIEW

- **Work item:** follow-up to merged PR #1092; branch `fix/tga-m2-snapshot-projection-integrity`.
- **Initial defect:** reconstruction checked snapshot parseability, model validity, and matching `system_id`, but did not require the snapshot to agree with the visible nodes/edges/constraints projection.
- **Repair:** regenerate the canonical envelope from the reconstructed source at the same revision and require exact equality before returning a round-trip result.
- **Regression tests:** reject a tampered visible node projection and reject a tampered snapshot title even when `state_id` is unchanged.
- **Boundary:** this is internal consistency, not source authentication, immutable storage, provenance verification, or scientific truth.
- **Verification:** exact-head CI and independent reproduction pending. Do not promote status until both are evidenced.
- **Disposition:** UNDER REVIEW.


### M2.6 — Snapshot-only tampering and digest binding — UNDER REVIEW

- **Work item:** follow-up PR #1098, branch `fix/tga-m2-snapshot-projection-integrity`.
- **Observed failure:** the first exact-head adversarial suite found that changing a snapshot-only field (the source title) did not alter the visible envelope projection, so canonical projection regeneration alone did not detect the change. Full-suite result at head `acac409533bb48a6bf590f0edbd626b029dba654`: 1 failed, 2571 passed, 40 skipped, 35 subtests passed. The targeted M51 test passed; failure was the new snapshot-only tampering oracle.
- **Root cause:** source fields absent from the visible structured projection have no second representation against which to compare. An embedded canonical projection check cannot detect a change to a field that exists only in the snapshot.
- **Repair:** store a separate SHA-256 digest record for the exact canonical snapshot bytes; require exactly one snapshot and one digest; recompute and compare the digest before parsing; then regenerate and compare the complete structured envelope projection.
- **Regression tests:** snapshot-only title tampering, visible projection tampering, missing digest, and digest tampering.
- **Security limit:** an embedded digest detects isolated/accidental modification, but an attacker able to replace both snapshot and digest can recompute it. Authenticity requires an externally trusted digest/signature and protected storage.
- **Verification:** the observed failing run is preserved; latest repaired-head CI is pending. Independent reproduction not performed.
- **Disposition:** UNDER REVIEW.


### M2.6 verification correction — Ruff import-group failure

- **Observed exact PR-merge-head failure:** TGA contract workflow run `52603944284`, job `162776738361`, checked out merge commit `92873e9874fd320ccb4bf09760ea2ee845c70c7c` (PR head `2b37bbe492d00b9aa14700c6fae6bdac52654457` merged into base `1f811b14753bab06c8a484607906208673ff1306`).
- **Failure:** Ruff `I001` in `tests/test_tga_typed_tic_adapter.py`; the standard-library `json` import and third-party `pytest` import lacked the required blank-line group separator. Schema validation and regression tests were skipped because lint failed first.
- **Repair:** commit `9a0fe5cd4cc92995e0d05ee0e532eba1e847da8f` inserts the import-group separator. No production behavior changed.
- **Verification:** repaired-head TGA workflow and exact-head full-suite rerun are pending. Do not infer test status from the prior lint-blocked run. Independent clean-checkout reproduction remains pending.
- **Disposition:** UNDER REVIEW.

### M2.6 merge reconciliation with `main` — UNDER REVIEW

- **Observed:** merging `origin/main` at `901c80d42f1aaf1c68bc3e4fe2b576da79368847` into PR #1098 conflicted because `main` had independently gained the same snapshot-digest and projection checks (PR #1097), followed by attestation code that depends on them.
- **Resolution:** `main`'s `src/imia/tga_adapters.py` is authoritative, including its bare-hex digest record. This branch's prefixed digest format and error messages were dropped; the M2.5/M2.6 repair commits above are historical and no longer the merged implementation. The only added test relative to `main` rejects a wrong digest value.
- **Naming:** these curriculum module IDs are distinct from the `TGA_OMEGA_M2_6_PROVENANCE_ATTESTATION.md` milestone.
- **Reusable lesson:** before extending a follow-up branch, compare it with the current base; two encodings of one record format are a compatibility conflict, not just a textual one.
- **Disposition:** UNDER REVIEW; exact-head CI and independent reproduction pending.

### M14.18 — UEE–IMIA interoperability novelties — UNDER REVIEW

- **Work items:** IMIA PR #1102 (merged) and companion UEE PR #5 (open/draft at inspected revision).
- **Finding:** equal dimension counts do not imply semantic equivalence. Five operational mappings are typed; UEE Verification is gate-only; IMIA Recovery is host-specific. Merge commit: `901c80d42f1aaf1c68bc3e4fe2b576da79368847`.
- **Finding:** authority is compositional: canonical registry, ResearchEventStore, CampaignEvidenceRegistry, and TECT-X retain distinct responsibilities. UEE import cannot promote IMIA coverage or claims.
- **Finding:** UEE PR #5 validates exact catalog/registry bytes, SHA-256 digests, E001–E160 continuity, definition consistency, dependency reciprocity, and exclusion semantics. Head `ac4e72d234693cacd9c827bf97c459ee7059c6bc`; exact-head CI #52614066125 passed format/tests/Clippy. PR remained open/draft.
- **Finding:** 160×6=960 is a possible assessment-slot space, not 960 applicable or verified controls.
- **Finding:** six lifecycle dimensions and ten TGA-Ω topology dimensions are orthogonal; unmapped semantics remain UNCLASSIFIED.
- **This increment:** documentation only. No runtime adapter, event handler, coverage PASS, evidence record, or TECT-X transition.
- **Limitations:** SHA-256 is not authenticity; IMIA importer NOT IMPLEMENTED; end-to-end integration FURTHER TESTING; independent reproduction NOT PERFORMED; no novelty-priority, patentability, scientific-proof, or P-vs-NP claim.
- **Next:** after UEE importer is merged/versioned, implement a read-only IMIA adapter over existing authorities; test stale snapshots, drift, replay/interruption, and authorization failure.


### R25-20 — DIMACS-bounded DRAT wire decoding — IN PROGRESS

- **Work item:** IMIA PR #1107, branch `research/r25-wire-variable-bound-refinement`; current repair lineage includes Lean proof correction `e1e0b56d43cc6151f363e5d330ffd110f6217448`.
- **Observed semantic gap:** Rust's DRAT text decoder enforced the DIMACS header variable count, while the typed Lean wire decoder only enforced signed-i64 range and zero rejection. This permitted a typed Lean literal outside the declared formula variable domain.
- **Implementation:** added bounded Lean literal and clause decoders, a successful-decode range theorem, Lean boundary fixtures, and Rust tests for positive/negative inclusive upper bounds, zero-variable formulas, and all-or-nothing record rejection. The scoped eventuality matrix records out-of-range, zero-domain, cross-language disagreement, legacy unbounded-decoder misuse, proof-script failure, skipped dependent checks, and unclassified workflow failures.
- **Failed approach preserved:** first Lean theorem proof used `split` after simplification had eliminated the conditional. Exact-head logs at prior PR head `9bf350478722a1a7ee919fedfecae6c0ec0b6c55` identified the failure at line 346. Replaced with explicit `by_cases` on the range predicate; theorem statement unchanged.
- **Prior-head evidence only:** Rust CNF, DRAT assurance, event catalog, universal registry, and fresh-hosted-runner E19 DRAT corpus workflows passed at the prior head. The three-language and canonical-polynomial workflows failed at the Lean proof. Their passing subchecks do not verify the new Lean theorem.
- **Current status:** corrected theorem has NOT YET BEEN VERIFIED at the latest branch head; no Lean kernel build, axiom audit, or adversarial Lean fixture result is claimed. Independent DRAT reproduction of the new bounded Lean bridge is NOT PERFORMED. Generic push workflows produced failure conclusions with empty job records and remain UNCLASSIFIED/BLOCKED.
- **Scope limit:** no proof of Rust JSON-byte parsing, Serde representation refinement, full Rust-to-Lean refinement, DRAT soundness, or unrestricted complexity result. This cycle does not establish P ≠ NP.
- **Disposition:** IN PROGRESS; keep PR #1107 draft until corrected-head CI, Lean kernel build, axiom audits, and applicable reproduction pass.

### M14.19 — UEE–IMIA runtime authority bridge (IN PROGRESS)

- **Work item:** IMIA PR #1108, branch `feat/uee-imia-runtime-bridge-v1`.
- **Observed architecture:** the canonical UEE catalog and registry define 160 event IDs; IMIA already provides ResearchEventStore, CampaignEvidenceRegistry, and TECT-X Controller as distinct authorities.
- **Failure modes addressed:** snapshot byte tampering; malformed or incomplete event inventories; catalog/registry definition drift; absent or invalid campaign evidence; incomplete reproduction checks; missing/non-accepting TECT-X decisions; governance decisions that omit campaign evidence.
- **Implementation:** a fail-closed adapter validates caller-pinned catalog/registry bytes and digests, checks E001–E160 continuity and duplicated definitions, validates a registered campaign, observes an explicit TECT-X decision, and appends a bound observation to ResearchEventStore.
- **Important architecture limit:** CampaignEvidenceRegistry and TECT-X Controller are in-memory. The adapter explicitly records this and does not claim cross-store atomicity or durable governance.
- **Regression tests:** valid append, digest tampering, definition drift, non-accepting TECT-X decision, campaign validation failure, and missing TECT-X evidence references.
- **Authority boundary:** no claim transition, coverage promotion, event-handler implementation inference, source authenticity, or scientific truth is asserted.
- **Verification:** exact-head CI has not yet produced a workflow run at the time of this entry. Independent clean-checkout reproduction not performed.
- **Disposition:** IN PROGRESS; do not mark complete until exact-head CI passes and independent reproduction is recorded.



### R25-20 — DIMACS-bounded DRAT wire decoding — verified merge-head evidence

- **Work item:** IMIA PR #1107; merged commit `cb13cfc8073e5d47bcf7d22195ef122231d080e6`; exact tested source head `350caf7fb9e0c0082c1ca1d68d3620deacac493f`.
- **Implementation:** bounded Lean literal/clause decoder, range theorem, Lean boundary fixtures, Rust boundary/whole-sequence rejection tests.
- **Corrected proof:** prior `split` failure replaced with explicit `by_cases`; exact-head IMIA three-language assurance run `52621090212` passed its Lean formal library build, RAT preservation axiom audit, RAT semantic adversarial fixtures, and DRAT sequence axiom audit.
- **Exact-head tests:** Rust CNF `52621090062` passed format/tests/Clippy; DRAT assurance `52621090148` passed schema, Rust, Clippy, and pinned DRAT-trim differential checks; event catalog validation `52621090282` and Universal Eventuality Registry `52621090213` passed.
- **Independent evidence:** E19 fresh-hosted-runner reproduction `52621090161` passed its E17/E18 corpus. This is not independent reproduction of the new DIMACS-bounded Rust/Lean boundary specifically.
- **Additional assurance:** C++ witness and DRAT checks, sanitizers, polynomial formal workflows, Lean replay, and SageMath reference passed at the exact tested source head (workflow IDs recorded in the continuity register).
- **Unresolved:** generic push CI `52621085214` and curriculum-evidence `52621086869` failed with zero jobs exposed by the GitHub API; cause UNKNOWN, not a source-code diagnosis. Specific Rust-vs-Lean differential reproduction of the new bound contract remains NOT PERFORMED. Full JSON-byte-to-Lean refinement NOT IMPLEMENTED.
- **Disposition:** implementation and scoped formal theorem VERIFIED at merge head; broader campaign IN PROGRESS. This cycle does not prove DRAT soundness generally or P ≠ NP.



### R25-21 — DIMACS-bounded typed DRAT record contract — IN PROGRESS

- **Work item:** follow-up branch `research/r25-record-level-variable-bound-contract`, based on main `01ed13158c1c32be2904d52833a1986b5f600e83`.
- **Observed gap:** R25-20 added bounded literal and clause functions, but legacy `decodeWireRecord` and `decodeWireRecords` still invoked unbounded decoders. The safe boundary existed but was not available as a record/collection-level API.
- **Implementation:** explicit `decodeWireRecordWithin` and `decodeWireRecordsWithin` APIs require the DIMACS variable count, preserve Add/Delete identity, ordered clauses, and source lines, and reject a complete record/sequence on any out-of-range literal.
- **Formal addition:** theorem for exact bounded clause projection at the record boundary; theorem for ordered bounded clause projection across a successfully decoded collection. Lean examples cover both signs at the inclusive boundary, in-record and later-record failures, zero-variable empty clause, and zero-variable literal rejection.
- **Rust regression additions:** Add/Delete inclusive-bound acceptance, invalid later Add/Delete rejection, atomic sequence failure, zero-variable empty/nonempty distinction, and physical line provenance.
- **Failure history:** no new compile/test failure observed yet; this is not evidence of success. Exact-head CI and Lean kernel build remain pending.
- **Architecture note:** old unbounded adapters remain for compatibility. Consumers requiring DIMACS validity must call the explicit bounded APIs; audit and migration of all downstream consumers remains open.
- **Independent reproduction:** NOT PERFORMED. JSON-byte/Serde-to-Lean refinement NOT IMPLEMENTED. No DRAT soundness or P ≠ NP claim.
- **Disposition:** IN PROGRESS; do not mark complete until exact-head Rust format/tests/Clippy, Lean build/axiom audits, and relevant adversarial workflows pass.


- **Observed failure:** initial Rust CNF run `52624682065`, job `162847676664`, failed `cargo fmt --check` because the new test file had one extra blank line and two overlong lines. Rust tests and Clippy were skipped.
- **Correction:** commit `d2b424adf0b08b284cc0c936dec3c16afe42ef84` applies rustfmt's requested layout. Preserve the failed run as historical evidence; corrected-head verification is pending.


- **Corrected-head Rust verification:** workflow `52624844372` at `ab707253624616f41c425a94588cfc0a37af64ff` passed formatting, all-target tests, and Clippy with warnings denied. This supersedes the earlier formatting-only failure for the Rust gate.
- **Remaining gates:** aggregate Lean build/axiom audits still running; independent reproduction of this new record-level bound contract remains NOT PERFORMED.



### R25-22 — bounded-only Lean DRAT record API — IN PROGRESS

- **Work item:** continuation on branch `research/r25-record-level-variable-bound-contract`, draft PR #1110.
- **Consumer audit:** GitHub code search and source inspection found no in-repository production consumer of the unbounded Lean record/collection adapters; the only call sites were the bridge's own fixtures. The Rust parser already takes an explicit DIMACS variable count.
- **Implementation:** removed the unbounded Lean `decodeWireRecord` / `decodeWireRecords` entry points and migrated fixtures to `decodeWireRecordsWithin` with an explicit bound. The bounded APIs are now the only record-level decoding route.
- **Formal obligations added:** bounded record source-line and kind preservation; bounded collection cardinality, source-line ordering, and kind ordering. The bounded clause projection theorem remains in place.
- **Compatibility:** callers outside the repository using the removed names must migrate to the bounded APIs. External downstream dependencies were not available to audit.
- **Failure history:** no new failure observed at authoring time; absence of a build result is not a pass. Exact-head Lean build and axiom audits are pending.
- **Still open:** JSON-byte/Serde-to-Lean parser refinement, independent reproduction of the bounded contract, and semantic DRAT soundness beyond the existing abstract transition obligations.
- **Disposition:** IN PROGRESS; retain draft status pending exact-head hosted verification.



- **R25-22 workflow intake:** code head `2bde72b26f45c633ef5375e1253f0ec33854fa77`; IMIA three-language assurance `52625810020`, Rust CNF `52625810286`, real Lean replay `52625810440`, C++17 DRAT `52625810142`, registry `52625810122`, E14 axiom fixture `52625810035`, catalog `52625810005`, and Lean-to-Rust fixture bridge `52625810162` were queued at last inspection. No pass is claimed.
- **Reproduction:** E19 run `52625809952` passed E17/E18 corpus reproduction only; independent reproduction of this bounded API migration remains NOT PERFORMED.
- **Unclassified failures:** generic push CI `52625802284` and curriculum intake `52625803723` failed with zero jobs exposed. Cause UNKNOWN; do not attribute to source changes.

### R25-22 — Lean fixture/API drift repair (IMPLEMENTED; verification pending)

- **Failure:** exact-head three-language assurance run 52625810020, Lean job 162851498337, failed at DRATWireRecordBridgeFixtures.lean:40, :141, :150, and :160–174.
- **Root cause:** fixture calls remained after three supporting literal projection theorem declarations were absent from DRATWireRecordBridge.lean; the finite cardinality fixture also relied on a simplifier proof that left a goal open.
- **Correction:** restored the successful-decode polarity, zero-based variable-index, and nonzero theorems; replaced the closed cardinality fixture's simp proof with decide.
- **Regression discipline:** retain the failed run and exact diagnostics; do not treat skipped axiom audits/adversarial fixtures as PASS. Re-run the complete Lean aggregate and downstream gates at the corrected head.
- **Verification status:** new corrected-head workflows are queued. This is not yet a verified repair and no independent reproduction is claimed.
- **Reusable lesson:** keep formal helper lemmas and their fixtures in API lockstep; when removing a public decoder entry point, inventory theorem dependencies as well as function call sites.

- **Proof robustness follow-up:** commit 3961b54bcb3e1a81fb60879a67dc45e476ba5b15 makes the nonzero projection proof use an explicit equality hypothesis and substitution. The theorem statement and decoder semantics are unchanged.
- **Independent reproduction boundary:** E19 run 52628143787 PASS independently exercised E17/E18 DRAT reference/profile corpora plus E22/E23/E24 fuzz, metamorphic, and adversarial suites. It does not cover the R25-22 Lean bounded record API or restored projection theorems; do not mark this work item independently reproduced.



## GTP-01 — Universal theorem representation (IMPLEMENTED; VERIFICATION PENDING)

See [GTP-01 curriculum module](curriculum/GTP_01_UNIVERSAL_THEOREM_REPRESENTATION.md).
The repository already had a Lean formal-check adapter, ProofRegistry,
theorem-to-claim traceability, and prerequisite audit. GTP-01 adds the common
theorem input contract and reuses ProofRegistry rather than introducing a
parallel claim authority. Unit tests, schema validation, exact-head CI,
adversarial review, and independent reproduction remain pending. Structural
contract validity is not mathematical proof or claim acceptance.


## Engineering cycle — PR #1121 GTP-01 Ω∞ eventuality repair

**Status: IMPLEMENTED IN BRANCH; EXACT-HEAD VERIFICATION PENDING**  
**Branch:** `feat/general-purpose-theorem-contract-v1`  
**Repair baseline:** `2987dc27f7383c151fec06ab8174afdf0e491058`  
**Latest inspected repair commit at curriculum entry:** `6f294923c98db1b98173403230edbd73e1b6b9a1`

### Original gaps and diagnosis

- Python theorem validation accepted missing required arrays and omitted formalization status because it used permissive defaults.
- Unknown fields were not rejected consistently with the JSON Schema.
- A separate conclusion could disagree with the submitted proposition.
- Self-dependency was not explicitly rejected.
- The GTP-01 component had no bounded local eventuality inventory linked to executable catalog validation.
- Existing global E001–E160 taxonomy and Rust EventJournal were already present. A parallel event registry or new journal would have duplicated authorities and risked false canonical coverage.

### Corrected implementation

- Hardened theorem contract validation for required/unknown fields, exact statement/conclusion fidelity, and self-dependency.
- Added four boundary regression tests.
- Added a 23-event GTP-local overlay and Draft 2020-12 schema.
- Kept all local events explicitly UNCLASSIFIED with investigation_required=true until canonical taxonomy review.
- Added a fail-closed Python catalog validator and five validator tests.
- Added Ruff, JSON schema syntax, and catalog validation steps to the existing CI workflow.
- Updated the existing global eventuality matrix, coverage requirements, failure-injection, recovery/replay, state-transition, and acceptance documents instead of creating competing global files.

### Failed hypotheses / avoided changes

- Do not allocate new canonical E001–E160 IDs locally; the canonical inventory is controlled centrally.
- Do not infer runtime event coverage from catalog/schema presence.
- Do not claim Python-to-Rust event emission: the Rust EventJournal exists, but a direct GTP adapter remains unimplemented.
- Do not mark any of the 23 local event coverage dimensions PASS before exact-head behavior tests and evidence exist.

### Verification and residual risk

- Unit tests and schema validation: PENDING exact-head CI.
- Rust eventuality journal tests: PENDING exact-head workflow.
- Independent reproduction: NOT PERFORMED.
- Formal Lean state-transition proof/refinement: NOT IMPLEMENTED for this GTP overlay.
- Event coverage: 23/23 entries present; 0/23 PASS in each of six dimensions (all NOT_TESTED).
- Remaining risks: no durable GTP event-emission adapter; no per-event fault injection/recovery integration; no canonical taxonomy mappings; theorem schema/validator differential edge cases remain subject to CI and adversarial review.

### Reusable lessons

- Treat JSON Schema and runtime validation as one contract and test both directions.
- Preserve exact proposition text; do not silently reinterpret conclusion fields.
- Component-local event IDs must not inflate canonical taxonomy coverage.
- Inventory validation and runtime event coverage are separate evidence classes.
- Reuse the existing Rust EventJournal, ProofRegistry, TECT-X, and CampaignEvidenceRegistry; never create competing authorities.

### Next action

Run exact-head CI, inspect job logs, fix all observed failures, add per-event executable tests and the GTP-to-Rust event adapter, then request independent reproduction. This cycle remains UNDER REVIEW until those gates pass.


### GTP-01 curriculum addendum — strict contract and component eventuality overlay

- **Implementation commit before curriculum update:** `e1ef56a60870eeffc6eb36aac47a539fa2e14508`.
- Added GTP-01 component eventuality inventory (23 local events), schema, validator, and negative tests.
- Hardened theorem boundary validation for mandatory fields, unknown keys, formalization status, exact statement/conclusion equality, and self-dependencies.
- CI workflow now runs Ruff on the new Python files, parses the theorem schema, and invokes the local event catalog validator.
- Existing eventuality master matrix, coverage, failure injection, recovery/replay, transition model, and acceptance test documents now link the GTP overlay.
- Coverage remains 0/23 PASS in each of six dimensions; all 23 are NOT_TESTED. This is deliberate and evidence-conservative.
- Exact-head CI has not yet produced a passing result. The CI and curriculum-evidence push runs on the latest inspected commit completed FAILURE with zero jobs returned by the GitHub Jobs API; cause UNKNOWN. Separate PR workflows remained queued at last poll.
- Independent reproduction NOT PERFORMED; Lean/Rust refinement NOT IMPLEMENTED; direct GTP-to-Rust journal adapter NOT IMPLEMENTED.
- **Disposition:** UNDER REVIEW; keep PR draft and open.


### GTP-01 Rust journal adapter increment

- **Code commit:** `1a595eba820a7a7c8bc109a7807614571e049ba4`.
- Added `EventJournal::append_gtp_scoped` to the existing Rust journal.
- Enforces GTP-local IDs 001–023, preserves the local ID in event_type, and forces canonical event_id to UNCLASSIFIED.
- Added Rust tests for accepted local scope append and invalid local ID rejection.
- **Status:** IMPLEMENTED; Rust test execution pending exact-head CI. This does not complete Python-to-Rust integration or per-event recovery coverage.


### GTP-01 schema/runtime parity repair

- **Implementation commit before this curriculum update:** `8e5a874b578ad86cd6c644efca77c3b8839561cd`.
- Reviewed the JSON Schema and Python validator as one boundary contract.
- Corrected proof-obligation schema so either non-empty `statement` or `text` is accepted consistently; corrected stable schema identifier.
- Expanded Python validation to check optional artifact names, text fields, source-reference arrays, dependency arrays, variable domains, and assumption dependency edges.
- Added parity and malformed-reference tests; removed an unused import from the new eventuality test module.
- Tests are authored but not yet observed passing on exact PR head. The new schema/validator changes must pass exact-head CI before acceptance.


### GTP-01 focused workflow integration repair

- **Workflow implementation commit:** `01d2764ee979f6da28acaa8d035159c32ea996e6`.
- The existing eventuality-catalog validation workflow previously validated the canonical catalog only and did not trigger on GTP-local contract files.
- Expanded PR and main-push path filters to include the GTP overlay, theorem contract, schema, validator, and tests.
- The focused workflow now installs the project `[dev]` dependencies, validates the theorem schema, runs the GTP event catalog validator, runs Ruff on changed Python files, and executes both GTP regression test modules.
- This uses the existing registered workflow; no new workflow name or competing CI intake was introduced.
- The exact-head focused run was queued at inspection; no pass result is claimed.
- The general CI and curriculum-evidence push runs continue to report workflow-level FAILURE with zero jobs exposed; cause UNKNOWN. The focused PR workflow is the executable validation path while that infrastructure issue is investigated.


### GTP-01 malformed-enum fail-closed hardening

- **Validator commit:** `a2112a868a504831e07223aba27120ae0daa9c5f`.
- **Regression-test commit:** `b56daab1918364e9f27a215a7ec7449497d1a105`.
- Hardened enum validation for theorem formalization status, scope kind, variable quantifier, and proof-obligation status. Non-string JSON values (including arrays and objects) now produce validation errors rather than reaching set membership and raising `TypeError`.
- Added parameterized adversarial tests for these malformed values.
- Exact-head CI is still not established: the latest inspected push-triggered CI and curriculum-evidence runs were workflow-level failures with zero jobs returned by the GitHub Jobs API; no check-runs/statuses were exposed on the prior exact head. Cause remains UNKNOWN. The newest commits have not yet produced observable check runs.
- This is input-boundary hardening only. It does not prove theorem validity, discharge obligations, implement Lean refinement, or establish the 23-event runtime coverage.
- **Disposition:** UNDER REVIEW; PR remains draft and unmerged.

### M14.21 — IMIA-ALR Rust evidence verifier cross-language repair (IN PROGRESS)

- **Work item:** PR #1117, branch `fix/imia-alr-rust-format-ci`; latest inspected branch head `25df6cef305b9bf3c3e5d1093f39df5cfa519315` (code/CI implementation commits precede the final documentation-only commit).
- **Objective:** make the independently implemented Rust verifier accept only Python-produced ALR evidence bundles whose canonical digest, replay digests, ledger, synthetic markers, sample bindings and claim gate satisfy the shared contract.
- **Observed failures:** exact-head focused ALR run `52634754398` at code head `e4742d8857d34662390c8b40023a450e83d68219` passed Python ALR regressions and Rust tests/build, then failed `test_python_bundle_is_accepted_by_rust_verifier` with `bundle content digest mismatch`. Earlier pre-repair run `52632377063` failed Clippy on `unnecessary_map_or` and `collapsible_if`; those lint defects were repaired in `e4742d8857d34662390c8b40023a450e83d68219`, whose later three-language and IRRL runs passed.
- **Confirmed secondary mismatch:** `src/imia/alr_closed_loop.py` still used Python's default ASCII escaping for replay digests while the Rust verifier's digest path emitted UTF-8. The interop fixture now includes Unicode in the experiment title/objective and measurement name; replay canonicalization now uses `ensure_ascii=False`.
- **Numeric compatibility hypothesis:** the single prior `2.0`/Unicode known vector did not exercise Python's exponent-token and negative-zero serialization. Rust `serde_json` is now built with `arbitrary_precision` to retain original JSON number lexemes, and tests pin `1e-06`, `1e-07`, `1e+20`, `-0.0`, and Unicode. The end-to-end fixture now includes a `1e-7` uncertainty. This is a hypothesis-driven repair; it is NOT confirmed until the exact-head workflow passes.
- **Implementation commits:** `f31ff2c1ce0bbc5cc980b2b377aa477bcaff3ab3` (arbitrary-precision JSON numbers); `4d259fc8b9bdd0b877d2af8dbcc96cdd4781d9f4` (UTF-8 replay digest); `3cfdf2b46a3582aadbf8dc19e9544c10911bb0d8` (numeric adversarial vector); `9ce0739d5ed534facdf6662849dccaf9bf15dae4` (Unicode interop fixture); `1387b0830dec53aad0a250347aad314bb0e301e6` (exponent-form uncertainty fixture); `7c07d8a63dcac8c427ab5f0c5922e5c319d7a05d` (focused workflow branch trigger); `25df6cef305b9bf3c3e5d1093f39df5cfa519315` (scoped eventuality documentation).
- **Eventuality inventory:** `docs/ALR_RUST_EVIDENCE_VERIFIER.md` records local ALR-JSON conditions, test oracles, and explicit NOT_IMPLEMENTED boundaries. Local labels are not E001-E160 assignments; canonical taxonomy mapping remains UNCLASSIFIED pending review. ResearchEventStore, CampaignEvidenceRegistry, and TECT-X remain the authoritative event, reproduction, and governance components.
- **Verification:** at the time of the last poll, focused ALR run `52639811356` and the aggregate three-language, IRRL, receipt-verifier and other PR checks were queued at source head `7c07d8a63dcac8c427ab5f0c5922e5c319d7a05d`. The subsequent `25df6cef...` commit changes documentation only and has no verified run yet. No final-head test/Clippy/interoperability pass is claimed.
- **Independent reproduction:** NOT PERFORMED. **Formal proof:** NOT CLAIMED; a serializer test suite is not a proof of cross-language implementation refinement.
- **Residual risks:** PR branch is 21 commits ahead and 34 behind current main at last comparison; reconcile ancestry before merge. Stateless verifier does not own durable event persistence, crash/resource recovery, origin authentication, TECT-X authorization, or independent reproduction. Generic push CI and curriculum-evidence runs previously failed with no jobs exposed; classify UNKNOWN/UNCLASSIFIED, not as code failures or passes.
- **Disposition:** IN PROGRESS / BLOCKED on exact-head focused ALR, Rust format/tests/Clippy, applicable aggregate checks, and branch-base reconciliation. Do not merge or mark this module complete until those gates are evidenced.

### R25-23 — executable JSON-byte to Lean bounded decoder (IMPLEMENTED; verification pending)

- **Prior boundary:** Rust already serialized typed `DratRecord` values to the shared `drat_records.v1.json` fixture, and Lean already decoded typed fields. The missing layer was actual JSON-byte parsing in Lean.
- **Implementation:** added `formal/lean/IMIA/Complexity/DRATWireJsonDecoder.lean` using Lean 4.37.1 `Json.parse`; exact three-key record schema; exact Add/Delete tags; integer-only literal and source-line decoding; and handoff to `decodeWireRecordsWithin` with explicit variable bound.
- **Positive behavior:** reads the same checked-in bytes as the Rust Serde integration test and checks six records, exact operation order, exact clause/literal order, and physical source lines.
- **Adversarial behavior:** 23 runtime negative inputs cover malformed JSON, top-level shape, missing/extra/duplicate fields, wrong types, unsupported tags, fractional/exponent numbers, zero and out-of-range literals, signed-i64 edges, and invalid source lines.
- **CI:** added a focused bridge workflow; integrated the executable into the existing three-language Lean job after `lake build IMIA`; and made the Rust CNF workflow run when the Lean decoder changes. Exact-head checks on the mainline-based follow-up PR are pending.
- **Verification status:** implementation committed; no exact-head pass until the Lean executable step and Rust shared-fixture test are observed successful. No independent reproduction.
- **Reusable lesson:** a typed-field theorem does not parse JSON. A parser boundary must consume the actual shared bytes, reject coercions/unknown structure, and call the same bounded decoder rather than reimplementing its semantics.
- **Scope limitation:** no proof of arbitrary Rust parser/Serde-to-Lean refinement, CNF bytes, database transition simulation, completion correspondence, general DRAT soundness, or P-vs-NP.

### R25-23 observed executable-entry failure and correction

- **Observed run:** three-language assurance run `52631760876`, Lean job `162871628870`, step `Execute Rust shared DRAT JSON fixture in Lean`, failed with `(interpreter) unknown declaration 'main'`. The aggregate `lake build IMIA` step had already passed; subsequent axiom and adversarial steps were skipped because the script invocation failed.
- **Root cause:** the executable declaration was nested inside namespace `IMIA.Complexity.DRAT`, while `lean --run` resolves a root-level `main` entry point.
- **Correction:** commit `817eb6a7f9bb0726270fb4d63009b9f01e6c7364` closes the namespace before declaring global `main` and uses fully qualified decoder/test references. No parser acceptance rule or formal decoder semantics changed.
- **Disposition:** harness integration defect corrected in source; exact-head rerun is still required. The old run remains FAILED and is not overwritten or promoted. Independent reproduction remains NOT PERFORMED.


### ALR-07 — durable structured verifier rejection journal (IMPLEMENTED; verification pending)

- **Prior foundation:** the Rust ALR bundle verifier, Python producer, Python-to-Rust interoperability test, and ALR-local eventuality adapter already exist on main. This increment does not duplicate them.
- **Implementation:** added `AlrVerifierRejection` and `append_alr_verifier_rejection` in `assurance/src/alr_eventuality.rs`. The adapter validates exact lowercase SHA-256 input/diagnostic digests, rejection code, and optional commit; writes a `CREATED → INVALID` lifecycle through the existing `EventJournal`; marks the terminal record `FAILED` and governance pending.
- **Unknown events:** local IDs outside ALR-EVT-001..015 are preserved in the event type and normalized to local ALR-EVT-015. Canonical `event_id` remains `UNCLASSIFIED`; no E001-E160 mapping or promotion is invented.
- **Tests authored:** ordinary rejection persistence and read-back, unknown local ID retention, and invalid-digest rejection before journal writes.
- **Failure modes / limitations:** the two appends are not atomic; interruption between them leaves a CREATED-only occurrence. The helper is not yet called by the verifier CLI. CLI parse/semantic rejection integration and restart fault injection remain pending.
- **PR / exact head:** [PR #1131](https://github.com/tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture/pull/1131), `17ca82ba7298605dddf815bbc3a199173a6a0677`.
- **Verification:** focused ALR workflow run `52648807645` and generic CI run `52648809182` concluded FAILURE, but the workflow-jobs endpoint returned no jobs for either. Root cause is UNKNOWN / UNCLASSIFIED; no test failure is inferred. No exact-head pass or independent clean-checkout reproduction is evidenced.
- **Disposition:** IMPLEMENTED; VERIFICATION PENDING / BLOCKED on actionable exact-head logs, then runtime CLI integration and interruption recovery tests. Do not merge or mark complete.

## GTP-02 — Human-reviewed theorem-to-Lean binding (IMPLEMENTED; VERIFICATION PENDING)

- Added `src/imia/gtp_lean_binding.py` to bind GTP-01 theorem-contract digest, exact proposition, assumptions, dependencies, source digest, and import list to the existing reviewed Lean runner.
- Required REVIEWED/FORMALIZED theorem metadata and explicit human statement/source attestation; exact source/import and assumption/dependency tampering are rejected before compiler invocation.
- Reused `imia.lean_sublemma_runner`; no second runner or proof registry was introduced.
- Added regression tests for positive binding, pre-review rejection, import mismatch, missing attestation, tampering, runner delegation, and fail-closed behavior.
- Lean acceptance remains distinct from semantic statement fidelity and mathematical claim acceptance. Claim promotion and ProofRegistry mutation remain false.
- **Verification:** tests authored; exact-head test/Ruff execution not yet observed. Independent reproduction NOT PERFORMED. No theorem proof or general theorem-proving capability is claimed.


## M14.22 — GTP-03–GTP-07 eventuality-aware repair (IN PROGRESS)

- **Work item:** PR #1130, GTP-03 through GTP-07 parallel engine slice.
- **Repository / branch:** `tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture`, `feat/gtp-03-07-parallel-engine-slice`.
- **Initial observed source head:** `4351f5608571dcfe91e5873b274f1cf085d022b5`; subsequent repair commits are recorded in the PR history. Final exact head must be re-read after all curriculum/continuity edits.
- **Initial failures:** GTP focused workflow runs `52647841810` and `52647843670` failed at Ruff before test execution. Findings: TRY004 (malformed catalogue record should raise TypeError), BLE001 (untrusted verifier exception handler lacked explicit lint justification), and I001 (unsorted test imports). Aggregate M51 equivalence run `52647843515` ran the full Python suite and failed one GTP test: it expected LIMIT_REACHED for a one-item iterator with a one-item budget, although the implementation's look-ahead observed true exhaustion. The run reported 2,667 passed, 41 skipped, 35 subtests passed, and 1 failed.
- **Root cause:** two lint-contract defects in implementation/test style and one incorrect test oracle. The budget test did not supply a candidate beyond the budget; it therefore did not exercise LIMIT_REACHED. The original status implementation was retained and the test was corrected to separately cover exact exhaustion and a stream with a second candidate.
- **Competing hypotheses:** (a) change production status semantics to label any fully consumed budget LIMIT_REACHED; (b) preserve stream-aware semantics and correct the oracle; (c) add a third ambiguous terminal state. Evidence supports (b): one look-ahead distinguishes exact exhaustion from an actual remaining candidate. The look-ahead consumes one candidate and this behavior is documented.
- **Corrected implementation:** record candidate iterator exceptions as ERROR; explicitly justify broad exception capture for untrusted candidate/verifier backends; classify unserializable verifier records; validate immutable lemma record digests on registration and retrieval; reject duplicate IDs and tampered catalogue records; preserve all claim-promotion flags as false.
- **Tests added:** exact exhaustion versus over-budget stream; verifier and generator exceptions; malformed candidate; unserializable verifier record; invalid digest/budget; missing artifact despite LEAN_ACCEPTED; finite limit and predicate exception; catalogue tamper/duplicate/invalid limit; theorem/status/axiom audit mismatch; duplicate benchmark IDs, unknown outcomes, and empty input. The exact-head workflow has not yet been observed passing after these edits.
- **Eventualities:** added `docs/GTP_PARALLEL_ENGINE_EVENTUALITY_MATRIX.md`, `docs/GTP_PARALLEL_ENGINE_EVENTUALITY_CATALOG.json`, and `schemas/gtp_parallel_eventuality_catalog.schema.json`. Events with no executable owner remain NOT_IMPLEMENTED; test-authored events remain NOT_TESTED until exact-head CI evidence exists.
- **Failed approach preserved:** changing production semantics solely to satisfy the original one-item LIMIT_REACHED assertion would have mislabeled a fully exhausted stream. The corrected test fixture uses a second candidate to prove the budget is reached.
- **Verification:** earlier focused runs failed at lint, and the aggregate run failed the test oracle. Repair tests and lint have been authored but not yet confirmed passing on the final exact head. No independent clean-checkout reproduction and no formal proof are claimed.
- **Residual risks:** the GTP-03..07 primitives remain stateless and do not provide durable event persistence, process restart/replay, timeout/cancellation/resource supervision, concurrency controls, authenticated lemma provenance, independent Lean-kernel replay, or TECT-X/CampaignEvidenceRegistry integration. GTP-06 remains a read-only consistency audit. GTP-04 remains finite. GTP-07 has no independent benchmark corpus. Canonical event taxonomy mapping remains pending.
- **Disposition:** IN PROGRESS / VERIFICATION PENDING. PR remains draft and unmerged. Do not promote GTP-03..07 acceptance until final-head focused tests, lint, compilation, aggregate CI, event-catalog schema validation, and branch-stack review are evidenced.

### GTP-02 repair cycle — binding revalidation hardening (IN PROGRESS)

- **Work item:** PR #1124, follow-up repair commits b6b405dfd59fddaa0e7377507b271df484c3a33f and 177281b1e76bb76ceec00756d088b9d0d05827be.
- **Observed baseline:** exact inspected head 7b998bc122df682f46d714fbae87a3a3dfd2534d; Eventuality Catalog Validation run 52645854542 failed at the GTP theorem-contract/component-eventuality step. The preceding JSON/catalog validation passed; whitespace check was skipped after the failure. Other workflows on that SHA reported success but do not supersede the failed workflow.
- **Root-cause candidates confirmed by source inspection:** reviewed metadata and theorem review state were not comprehensively revalidated by the public validator; source path correspondence was delegated to the lower runner rather than rejected at the GTP adapter boundary; the import-free fixture needed a literal multiline Lean source string.
- **Correction implemented:** validator now rechecks reviewer/specification/attestation/timestamp/theorem identifier/import metadata and REVIEWED/FORMALIZED status; verification checks the exact project-relative source path before runner delegation; tests add metadata tampering, downgraded review state, invalid timestamps, source-path mismatch, and a valid import-free source fixture.
- **Preserved boundaries:** no ProofRegistry mutation, claim promotion, semantic-equivalence proof, or theorem-proving capability is introduced.
- **Verification status:** implementation committed; exact-head CI for repaired head 177281b1e76bb76ceec00756d088b9d0d05827be not yet observed. Local execution and independent reproduction NOT PERFORMED. The original failed run remains a historical failure.
- **Residual risks:** import extraction is a deliberately narrow source-text check, not a Lean parser; reviewer metadata is not a cryptographic identity; trusted Lean source execution is not sandboxed; theorem statement fidelity remains human-attested only.
- **Next gate:** inspect the repaired exact-head workflow and job logs, resolve every failure, then independently reproduce positive and adversarial binding checks.

### M14.22 verification addendum — workflow queue and finalization boundary

- **Implementation/CI-wiring head before this addendum:** `e530ca30fc98c010727ec425f57428fad09404bc`.
- **Exact-head workflow observation before this addendum:** GTP focused runs `52649450041` and `52649452563` were queued; M51 aggregate run `52649452791` and ResearchOS integration run `52649452601` were also queued. No job-step result was available at that observation. Generic CI run `52649447079` and curriculum-evidence run `52649448507` completed with failure but exposed zero jobs; classify these as UNKNOWN/UNCLASSIFIED, not as code failures or passes.
- **Acceptance state:** all authored regression cases and JSON schema/catalog validation remain NOT_TESTED until the final-head workflows complete. Do not update event catalog statuses to PASS based on authored tests.
- **Next:** inspect the final head after this record update; poll the focused GTP workflow and aggregate checks; preserve exact logs and update event statuses only from observed outcomes.


### M14.22 branch ancestry addendum

- **Observed PR branch head before this addendum:** `9d6f1f1fe0e5ce3770b8d629091962031f9ad455`.
- **Current stacked base:** PR #1124 branch `feat/gtp-02-reviewed-lean-binding` at `2861cd7e42fe75c9dfaa1abd5d5f0b2e71445ed4`; comparison reported 46 commits ahead and 3 behind, with PR #1130 `mergeable=false`.
- **Base changes inspected:** GTP-02 binding validator, its tests, and the cumulative curriculum. The current base's GTP-02 repair-cycle curriculum section was copied into this branch so the curriculum additions are retained. The GTP-02 source/test files are inherited base changes and are not part of the GTP-03–GTP-07 repair scope.
- **Disposition:** content synchronization does not reconcile commit ancestry. Do not merge or mark PR #1130 ready while the base is ahead and GitHub reports mergeable=false. A proper branch update/rebase/merge operation and exact-head revalidation remain blocked.


### PR #1130 — GTP-03–GTP-07 exact-head lint/schema-test repair addendum (IN PROGRESS)

- **Repair commits:** `24ec613276dcae5f1a44d40cbe967307320fe36d` (malformed digest metadata raises TypeError); `d4ff5b3c192a543c3b42a94e0ad40a31a1711b49` (test imports); `c53d053581334497709d33e22465cc750ec7be2b` (regression test for non-string digest); `76ed1f7dc64ea89b59052cf8c300e9eebe890d1a` (UEE assurance-model crosswalk and boundary notes).
- **Observed failed exact-head run:** GTP parallel engines run `52651026570`, job `162981251745`, failed Ruff with TRY004 at `gtp_lemma_library.py:27` and F821 undefined `Path`, `json`, and `jsonschema` in the catalog schema test. The test import correction also required isort grouping.
- **Observed aggregate failure:** M51 equivalence run `52651026523`, job `162981252129`, passed its focused M51 test file, then full suite reported 2,689 passed, 41 skipped, 35 subtests passed, and one failure: the same catalog/schema test raised NameError because `Path` was not imported. This was a test harness defect, not evidence of a GTP algorithm failure.
- **Correction:** malformed non-string digest metadata now raises TypeError; schema test imports json, Path, jsonschema, and pytest in sorted groups; an explicit regression test covers non-string digest metadata.
- **UEE alignment:** matrix now documents the six UEE dimensions (detection, classification, handling, persistence, governance, verification) and carefully distinguishes them from local GTP event handling. Recovery is not silently mapped to persistence or verification. UEE's starter schema is not treated as an approved populated E001–E160 taxonomy.
- **Verification:** repaired exact head `76ed1f7dc64ea89b59052cf8c300e9eebe890d1a` has nine GitHub checks queued at last observation, including focused GTP parallel engines, M51 equivalence, and other aggregate checks. No repaired-head test, lint, build, or CI pass is yet established. Independent clean-checkout reproduction NOT PERFORMED; formal proof and independent Lean-kernel replay NOT IMPLEMENTED.
- **Residual risks:** event journal/persistence and crash recovery, canonical E001–E160 taxonomy, 960 event-dimension obligations, authenticated provenance, TECT-X authorization, independent proof replay, and independently curated benchmark data remain pending. GTP-06 remains a consistency audit only.
- **Disposition:** implementation repair committed; acceptance remains pending exact-head checks and independent reproduction. PR remains draft and unmerged.


### PR #1124 — GTP-02 Ruff import-order repair (IMPLEMENTED; FINAL-HEAD VERIFICATION PENDING)

- **Observed exact-head failure:** Eventuality Catalog Validation run `52669223127`, job `162996140887`, checked out PR merge ref `9098b2203a1af22bf959b3e0e54842d0e3affb3e` for head `21590de290a5e53706ccaf845e64c7717e9185c2`. Catalog/schema validation passed for 160 unique events. The local GTP validator reported all 23 local events as `NOT_TESTED` in all six dimensions. Ruff then failed only on `I001` in `tests/test_gtp_lean_binding.py`; the pytest step did not run.
- **Diagnostic method:** a temporary diagnostic workflow invocation ran Ruff's canonical auto-fix and printed the exact diff. It removed one excess blank line between the final first-party import and the `SOURCE` module constant; no import names or ordering changed. The diagnostic run `52672835029`, job `163007983655`, then completed successfully: Ruff auto-fix found/fixed one I001, the focused theorem-contract/GTP tests reported 45 passed, and `git diff --check` passed.
- **Permanent repair:** removed that excess blank line in `tests/test_gtp_lean_binding.py` (commit `013416afdd38cd3a8a6877a6a18c1fe8c11d7860`). Restored the workflow to strict `ruff check` without auto-fix or diagnostic diff output (commit `fdcf71a1b2bf17cc3e8d588b2b8faa13c659615f`). The auto-fix diagnostic run is not treated as final-head strict verification.
- **Preserved boundaries:** no theorem proof result was inferred; no ProofRegistry mutation or claim promotion; all 23 local eventualities remain `NOT_TESTED`. The canonical 160-event catalog pass is catalog integrity only, not runtime six-dimensional assurance.
- **Remaining gates:** strict Ruff and pytest must run on the final exact head; aggregate CI and independent clean-checkout reproduction remain pending. The branch comparison currently reports 83 commits ahead and 8 behind `main`; ancestry synchronization and final exact-head validation remain pending. PR remains draft and unmerged.
- **Disposition:** source repair implemented; acceptance BLOCKED/PENDING final-head strict CI and branch ancestry review.


### PR #1183 — ALR durable scheduler / Ω∞ eventuality increment (IMPLEMENTED; EXACT-HEAD VERIFICATION BLOCKED)

- **Repository / work item:** `tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture`, PR #1183, branch `feat/imia-alr-durable-scheduler`.
- **Original implementation head:** `8d9cf10504d0682e181def1ec701e76266fc2fff`. The branch was synchronized to the generated merge base before repair; current implementation head at this entry: `d4c7ee3a64599ad1447c09b78f3697c18a73dc65`.
- **Observed baseline failure:** M51 run `52834532459`, job `163552404786`: focused `tests/test_equivalence_m51.py` passed; full `python -m pytest` failed with 2,936 passed, 42 skipped, 3 failed. The failures were (1) cancellation boundary fixture scheduled at the default +13h but attempted cancellation at +1h, so the test oracle was wrong; (2) two CNF artifact-reference cases where the diagnostic omitted the required `content-addressed` phrase.
- **Failed hypothesis preserved:** the initial suspicion that cancellation validation was ordered incorrectly was not supported by the fixture. The reservation was still before its start. Correct repair was to set the fixture start to +1h, not weaken or reorder the production safety check.
- **Corrected implementation:** cancellation replay now validates event experiment ID, reason, actor, timestamp format/timezone, pre-start condition, prior digest, and resulting digest; invalid semantic history is quarantined read-only. Replayed reservation views preserve cancellation metadata. CNF invalid-reference diagnostics now state the content-addressed requirement. Added actual persisted-event tampering injection, distinct from a rejected invalid append.
- **Ω∞ inventory:** added scheduler-local eventuality catalog and schema, bounded matrix, six dimension assessments, catalog-validation test, and ALR workflow registration. IDs `ALR-SCHED-###` remain local identifiers; no canonical taxonomy authority or competing registry was created. Accepted evidence counts remain zero pending exact-head CI.
- **Tests added/updated:** corrected `test_cannot_cancel_at_or_after_reservation_start`; added `test_replay_quarantines_cancellation_missing_required_provenance`; added `test_actual_persisted_event_tampering_is_quarantined_read_only`; added scheduler catalog/schema validation. Existing replay, idempotency, conflict, concurrency, cancellation, restart, and lab-isolation tests remain in the suite.
- **CI evidence:** baseline exact-head M51 run failed as above. Latest push run for the repaired branch was reported as failure with zero jobs; GitHub returned 403 when asked to retry because the run has no retryable jobs. The current exact head has no completed check-run evidence available at the time of this entry. Therefore no repaired-head tests, lint, build, or CI pass is claimed.
- **Independent reproduction:** NOT PERFORMED. Formal proof: NOT APPLICABLE to scheduler behavior and NOT PROVIDED. Physical laboratory validation and independent scientific reproduction: NOT PERFORMED.
- **Residual risks / blocked work:** durable one-time authorization consumption; trusted key lifecycle/revocation; operator-controlled recovery, replay and supersession; archival/retention; storage exhaustion/lock-timeout fault injection; vendor instrument drivers; hardware-in-the-loop interlocks; and independent laboratory replication remain unimplemented or blocked. SQLite remains a single-host/local-disk boundary. Scheduler remains planning-only.
- **ResearchOS / TECT lesson:** test names are not sufficient oracles; verify fixtures against the exact state boundary they claim to exercise. Distinguish a correctly rejected append from corruption of already-persisted history. A hash-valid event can still be semantically malformed; replay must validate the event-specific schema and transition preconditions. Do not infer root cause from a failed aggregate run without its failing traceback.
- **Disposition:** implementation committed; verification BLOCKED pending actionable exact-head ALR, full-suite, and assurance workflow results. PR remains open and unmerged.

### PR #1183 — Ω∞ scheduler event governance and follow-up CI observability (IMPLEMENTED; ACCEPTANCE BLOCKED)

- **Repository / PR:** `tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture`, PR #1183, branch `feat/imia-alr-durable-scheduler`.
- **Re-observed branch state:** head `67686c1baab3bd4ebe6abede37b7e515cf02bff8`; base `979ff8a7024e60710367222536d605238f34b8f2`; compare reported 69 commits ahead, zero behind. The branch remained open and unmerged.
- **Original failure and correction:** M51 baseline `52834532459`, job `163552404786`, reported 2,936 passed, 42 skipped, 3 failed. One scheduler test fixture did not place its cancellation at the actual start boundary; two CNF diagnostics did not contain the required `content-addressed` wording. Corrected the fixture and diagnostic without weakening the scheduler precondition.
- **Durable cancellation event validation:** replay checks cancellation experiment identity, reason, actor, timestamp syntax and timezone, pre-start boundary, prior reservation digest, and resulting reservation digest. Replayed reservation views retain cancellation metadata. A hash-valid but semantically malformed cancellation is rejected and surfaced as invalid history.
- **Adversarial persistence fixture:** added a test that edits an already persisted event JSON row and expects verification failure plus read-only quarantine. This is distinct from testing rejection of a malformed append.
- **Local eventuality inventory:** `schemas/alr_durable_scheduler_eventualities.json`, its JSON Schema, and `docs/ALR_DURABLE_SCHEDULER_EVENTUALITY_MATRIX.md` describe 18 bounded scheduler eventualities across six dimensions. Catalog counts are explicitly accepted-evidence counts and remain zero until exact-head CI evidence is attached. Local IDs do not replace the canonical UEE registry, ResearchEventStore, CampaignEvidenceRegistry, or TECT-X.
- **Current CI observation at head `67686c1baab3bd4ebe6abede37b7e515cf02bff8`:** four push workflows report failure: ALR focused tests run `52845365218`, CI run `52845363728`, curriculum intake run `52845366389`, and universal registry run `52845367576`. GitHub's jobs endpoint returned `total_count: 0` for each. Consequently, actionable step-level logs and test outcomes are unavailable; these are recorded as workflow failures with unknown cause, not as source-code failures or passes. Do not claim a rerun or repair without actionable evidence.
- **Workflow evidence limitation:** failed workflow conclusion with no job records is itself an observability eventuality. Preserve run IDs, exact head, endpoint result, and collection error; investigate workflow run creation, Actions permissions, event trigger, and GitHub API visibility. Never treat missing job records as zero failures or as a passing run.
- **Verification disposition:** repaired-head tests, lint, Rust build/tests, full suite, and assurance checks are NOT VERIFIED because no actionable job records were returned. Independent clean-checkout reproduction NOT PERFORMED. Formal proof NOT PROVIDED and is not applicable to the scheduler's operational correctness.
- **Residual risks:** SQLite local-disk durability and resource exhaustion; schema migration; authorization receipt replay/revocation; operator recovery and supersession; archival/retention; physical instrument dispatch and interlocks; independent laboratory reproduction; and six-dimensional event evidence remain pending or blocked. Scheduler remains planning-only.
- **Lessons:** distinguish event-store hash-chain validity from semantic event validity; test the exact temporal boundary rather than rely on test names; test tampering of persisted rows rather than only rejected appends; preserve exact workflow/run/head evidence when Actions reports failure without jobs; and do not promote a catalog row to PASS without six-dimensional evidence.
- **Disposition:** implementation and inventory additions committed; acceptance remains BLOCKED pending actionable exact-head CI, full-suite and independent verification. PR remains open and unmerged.

### PR #1183 — State-transition, event-envelope, and recovery contract increment (IMPLEMENTED; EXACT-HEAD CI BLOCKED)

- **Latest implementation head before this curriculum append:** `fbe10d13341f6d8ed38e068786ed2eb80750d954`; PR #1183 remains open and unmerged.
- **Additional Ω∞ deliverables:** event envelope JSON Schema; explicit reservation state-transition model; six-dimensional event coverage requirements; failure-injection plan; recovery/replay plan; and acceptance-test mapping.
- **Executable test extension:** the catalog test validates the event envelope schema and proves that a cancellation payload missing actor provenance is invalid. ALR workflow path filters now include these deliverables and the extended test.
- **Workflow evidence:** Universal Eventuality Registry run `52845800781` on the exact head concluded failure; GitHub's jobs endpoint returned zero jobs and the check-runs endpoint returned zero checks. Cause remains UNKNOWN / NOT ACTIONABLE. No repaired-head test, lint, build, full-suite, or assurance pass is claimed.
- **TGA-Ω reassessment:** structural/documentation/schema gaps narrowed; connectivity to TECT-X authorization, durable receipt consumption, CampaignEvidenceRegistry-governed independent reproduction, hardware interlocks, and operator-controlled recovery remains incomplete. Evidence, recovery, and governance remain blocked by missing exact-head workflow evidence and unimplemented operations.
- **Coverage:** 18 identified scheduler eventualities; six dimensions each have 0 accepted exact-head evidence / 18. Event statuses remain NOT_TESTED or NOT_IMPLEMENTED. No coverage product or numerical confidence score is asserted.
- **New eventuality:** a workflow can conclude failure while exposing no jobs, checks, or logs to the verifier. This is classified as an observability failure; its cause must not be guessed and its absence of logs must never be treated as success.
- **Next action:** restore actionable workflow observability and obtain exact-head results for the ALR focused suite, full Python suite, Rust verifier, CNF contract tests, and applicable assurance workflows. Then attach immutable test artifacts and digests to the local event catalog.

### PR #1183 — Newly discovered jobless-CI eventuality (BLOCKED; inventory expanded)

- **New event:** `ALR-SCHED-019` records a workflow that concludes `failure` while its job listing and check-run endpoint expose zero records. This is a critical observability failure with unknown root cause, not a proven source-test failure and never a pass.
- **Inventory update:** the scheduler-local eventuality catalog now contains 19 events. The catalog, schema validation test, matrix, coverage requirements, and acceptance-test mapping were updated. Six dimension denominators are 19; accepted exact-head evidence numerators remain 0.
- **Evidence preserved:** run `52845914012` at head `e79315da4d4afdf8995d35a852269245906c8fc1` reported failure and zero jobs; later commit checks at the next documentation-only head also exposed zero checks and no new run record. These observations remain historical and do not describe a verified test outcome for the current head.
- **Governance:** ALR-SCHED-019 is `BLOCKED`, not `PASS`; no test reference is claimed because the workflow observability path has not been repaired. Exact-head CI acceptance remains blocked.

---

## Agentic repair runtime — model planner and host-governed sandbox (2026-12-30)

- **Work item:** stacked implementation branch `feat/model-planner-bubblewrap-repair-executor`, following PR #1191 and merged PR #1192.
- **Baseline:** PR #1191 controller branch at `499e856cb076dd6a3e698ceef68214e10efaa26d`.
- **Observed gap:** the controller could classify selected CI failures and the orchestrator could validate supplied authorizations/receipts, but there was no connected model-backed structured planner or actual isolated patch/test executor.
- **Implementation:** add OpenAI-compatible HTTPS JSON planning with host-held API key, bounded request/response, redirect rejection, sensitive-log redaction, strict plan fields, and diff-derived path verification. Add bubblewrap executor that clones the exact authorized base into a disposable worktree, applies only allowlisted text diffs, disables network, clears environment, mounts no credentials, enforces host-selected command allowlists, applies output/time bounds, and records command results and diff digest.
- **Authority boundary:** model supplies diagnosis and patch only. Host supplies authorized repository/PR/head/path budget, test argv, timeout, and sandbox policy. No model command selection, secrets, network, commit, push, or merge. Independent review is a separate TECT-X acceptance input.
- **Eventualities:** added `docs/PR_REPAIR_RUNTIME_EVENTUALITY_MATRIX.md`; known pending cases are explicitly listed (redirect injection test, malformed/boundary fixtures, sandbox launch/apply failure injection, concurrency/restart and durable event receipt integration).
- **Tests:** `tests/test_pr_repair_runtime.py` covers planner credential/HTTPS/strict-output/path constraints and a real bubblewrap apply-and-test integration when bwrap is present. CI installs bubblewrap and runs the integration test. Results are pending for the exact PR head; no pass is claimed.
- **Residual risks:** bwrap isolation depends on Linux user namespace and host kernel configuration; the executor is not a hostile-kernel boundary. The local result is not remote exact-head CI, independent reproduction, or formal proof. Host must independently review resulting diff and create a new PR/commit under separate authorization.
- **Next:** obtain exact-head CI evidence; add fault-injection tests for every pending event; connect immutable task-event receipts; then integrate the existing W27.3 policy state store with durable external anti-rollback anchors.

## IDVN root-signed verifier policy and persistent anti-rollback (2026-12-30)

- **Work item:** PR #1193, branch `feat/idvn-root-signed-verifier-policy`.
- **Baseline:** PR #1184 merged; PR #1193 initially at `b0f25ff3a88ad3bb40ffcdfda2525360d867e4c3`.
- **Observed failure sequence:** exact-head focused CI first failed Ruff import ordering; after correction, test collection failed because the focused workflow omitted the existing `annotation-test` extra that installs cryptography. Both causes were read from actual job logs and corrected in the workflow/source.
- **Implementation:** resolve IDVN independent-implementation verifier keys only from W27.3 root-signed hash-linked history; enforce Ed25519, key ID uniqueness, lane scope, activation, expiry, revocation, and key length. Add SQLite WAL/FULL local policy head, versioned store schema, serialized exact-successor acceptance, independent external sequence/digest pin, database-loss/rollback detection, and explicit one-step reconciliation after a local commit but interrupted external anchor update.
- **History semantics:** historical snapshots are signature-verified at their signed issuance time; the latest snapshot must be active at the supplied verification time. Issue times must be monotonic and not future-dated. This allows long-lived complete history verification after older snapshots expire.
- **Adversarial coverage added:** wrong root/signature, policy tampering, scope mismatch, revoked/expired/not-yet-valid keys, stale pin, fork, database loss, interrupted anchor update, duplicate concurrent successor, unknown schema, malformed timestamps, and stale-pin assessment blocking.
- **Eventualities:** `docs/IDVN_POLICY_STATE_EVENTUALITY_MATRIX.md` enumerates lifecycle cases and test mapping. All remain NOT_TESTED for acceptance pending final exact-head CI.
- **Assurance boundary:** SQLite is durable local state, not rollback-resistant storage. The external pin must be retained and advanced by a separately protected host mechanism. Root-owner identity, trusted time, KMS/TPM custody, distributed consensus, and scientific truth are not established.
- **Verification status:** focused workflow run `52862237531` completed successfully on exact head `5bbd637f56396b8331be4c3872daf29b01967e3a`; both `Lint IDVN signed policy integration` and `Test IDVN signed policy and existing integration contracts` passed. The exact-head run exposed and drove the earlier Ruff import-order and missing `annotation-test` dependency repairs.
- **Mainline reconciliation (2026-12-31):** the implementation module, persistent state module, signed-history module, focused tests, IDVN workflow, anti-rollback guide, and event matrix are byte-identical between the PR head and current `main`. The old PR branch is 49 commits ahead and 363 behind current `main`; its remaining diff is stale workflow/curriculum/history documentation, so it must not be merged as-is. Current `main` full CI at `677811341a486b10643eae4176e77a37bfabdef2` has 7 successful and 4 in-progress checks at inspection time.
- **Assurance status:** focused IDVN tests/lint PASS on the matching implementation content. Current-main aggregate CI remains PENDING; independent clean-checkout IDVN reproduction and human security review are not established. The external anchor remains a host responsibility; no hardware anti-rollback, trusted-time, root-owner identity, or scientific-truth claim is made.
- **Next:** complete current-main CI, review the IDVN state-store/external-pin transition, and reconcile the remaining documentation without replaying stale branch history.


### E12 — Read-only exact-head PR repair evidence intake (IMPLEMENTED; VALIDATION PENDING)

- **Work item:** successor integration of the PR #1188 evidence collector on current mainline.
- **Implementation:** `scripts/collect_pr_repair_evidence.py`, `.github/workflows/pr-repair-evidence-agent.yml`, and focused regression tests. The curriculum intake workflow now tracks the new workflow.
- **Security correction during port:** restricted API calls to relative paths on the configured GitHub API origin. This prevents an absolute URL in API response data from receiving the collector's bearer token. A regression test asserts that an attacker-controlled absolute URL is rejected before any network call.
- **Evidence semantics:** exact-head check/workflow/job/step collection; stale-run, pending, successful-scope-limited, failed-job, and missing-job states remain distinct. The collector is read-only and cannot patch, approve, or merge.
- **Preserved boundary:** workflow success is not independent review or scientific acceptance. Missing job evidence is NOT_ESTABLISHED, not a diagnosed test failure.
- **Source lineage:** the original PR #1188 branch remains unchanged; this integration branch is based on current main after PR #1199 merge. Historical PR #1188 documentation is not copied wholesale because it contains stale status claims about other PRs.
- **Status:** source port and focused security regression implemented; exact-head CI, full suite, and review pending.


### E13 — Durable agent-run journal and TECT repair orchestration (IMPLEMENTED; EXACT-HEAD CI PENDING)

- **Source lineage:** selective port of useful #1187 changes onto a fresh branch based on current `main`; original stale branch remains unchanged.
- **Implementation:** append-only JSONL run journal with sequence/hash-chain validation; optional persistence for successful and partial agent-network runs; fail-closed reporting when persistence fails; structured seven-role TECT repair review orchestration; head-SHA-bound reports and digest-bound dossier; focused runtime workflow and tests.
- **Authority boundary:** adapters are caller-supplied and must be independently configured. This runtime does not itself provide model inference, credentials, sandbox isolation, GitHub writes, approvals, merges, or scientific truth. A review-ready dossier is only ready for independent human review, not TECT-X acceptance.
- **Storage boundary:** single writer per journal path. Hash chaining detects edits relative to the stored chain but does not prevent full-chain rewrite, authenticate the writer, or provide trusted time. External protected anchors and backup controls remain future work.
- **Verification:** source port prepared; exact-head Ruff, focused tests, and aggregate CI pending. No PASS or merge is claimed until current-head results are inspected.


### E145-E160 — Operations concurrency and lifecycle event adapter (IMPLEMENTED; EXACT-HEAD VALIDATION PENDING)

- **Implementation:** `src/imia/ueee_operations_lifecycle_events.py` adds a strict observation adapter for the canonical E145-E160 contracts, reusing the existing append-only `ResearchEventStore`.
- **Coverage added in tests:** all sixteen catalog event dispositions; E145 stable-key/input idempotency; E145 conflicting input rejection with E146 handoff; E147 optimistic version conflicts; E151 quota boundary; E152 digest mismatch; E157 schema-version distinction; orphan fail-closed behavior; E159 retention non-execution; E160 incident persistence and dependent-claim blocking.
- **Governance:** no claim-state transition, scientific-truth assertion, autonomous deletion, external-store repair, schema migration, or evidence restoration. Retention and recovery remain host-authorized operations. E156-E158 request revalidation/reassessment; they do not auto-promote or invalidate scientific claims.
- **Validation status:** implementation and regression tests are committed to the PR branch. Exact-head Ruff, focused pytest, aggregate CI, and post-merge reproduction have not yet been observed. Event coverage remains NOT_ACCEPTED pending those gates and operational evidence.


### PR #1278 — EQ-01 tuple multiplicity / IMIA Ω∞ repair cycle (IN PROGRESS)

- **Work item:** PR #1278, `research/navier-stokes-eq01-lean-combinatorics`; current source/test repair sequence `38b6612b3c2aa877aa5eefb468bb141a86ce42be` → `babc5aa3e41d7a55fd684e0531e52f17e6f6555a`.
- **Failure lineage:** two manual dependent-sigma equivalence repairs failed in Lean 4.37.1. The second failure showed `introN` had no binders in the `left_inv`/`right_inv` goals; earlier projection errors and all later parser/build errors remain preserved as failed attempts.
- **Reusable lesson:** before hand-writing a dependent equivalence, search the pinned Mathlib API for a canonical construction. The current candidate uses `Equiv.sigmaFiberEquiv` and a regression guards against reintroducing the fragile hand-written equivalence.
- **Ω∞ event references:** E073, E074, E077, E104, E135, E136, E143 in the existing canonical catalog. These references identify applicable event classes; they do not imply that all six coverage dimensions are implemented or tested. CI diagnostics are retained, but automated durable event-store/restart recovery for this failure class is not demonstrated.
- **Verification:** exact-head Lean build and aggregate CI for the latest test commit remain pending at entry time. TECT-X BLOCKED; theorem acceptance NOT_ACCEPTED; independent mathematical review/reproduction NOT PERFORMED. No mathematical claim beyond the finite tuple-counting statement is made.
- **Next:** exact-head CI, inspect every failed/pending job and artifact, add a regression for any new diagnostic, and update the event coverage and this curriculum only after evidence.



### PR #1278 Ω∞ addendum — branch reconciliation and unclassified CI anomaly

- **Mainline reconciliation:** merge commit `c07a5d0ebaef315ad277cb75eea8e312e6a0f9f0` brings the latest mainline changes into the repair branch. GitHub compare reports the branch ahead of main and zero commits behind; PR metadata reports mergeable=true. This is branch reconciliation only, not PR merge.
- **Unknown event record:** curriculum-evidence run `53139617240` on commit `76c117dcf4535c12054247b8f0be80bacd6c7ff3` concluded FAILURE, while the Actions Jobs API returned `total_count=0` and no job diagnostics. No source or infrastructure cause is inferred. A versioned occurrence record is stored at `research/navier-stokes/wp01-eq01-ci-unclassified-events.json` with `event_id=UNCLASSIFIED`, local scope `PR1278-CI-UNKNOWN-001`, investigation_required=true, verification UNVERIFIED, and governance DEFER. A regression validates the record against the existing canonical `EVENT_SCHEMA.json`. This Git-versioned record is not represented as a ResearchEventStore append; persistent runtime event-store integration remains a gap.
- **Canonical event mapping:** E073, E074, E077, E104, and E143 are PARTIALLY_MAPPED to the EQ-01/CI components in the existing `UNIVERSAL_EVENTUALITY_REGISTRY.json`. All six coverage dimensions remain NOT_IMPLEMENTED for each mapped event. E077 references the actual pinned declarations `formal/lean/lakefile.lean` and `formal/lean/lean-toolchain`; no dependency drift is asserted.
- **Formal API check:** the pinned Lean toolchain is `leanprover/lean4:v4.37.1`; `formal/lean/lakefile.lean` pins Mathlib v4.37.1. The pinned Mathlib source contains `Equiv.sigmaFiberEquiv`. This confirms API availability, not that the EQ-01 theorem compiles.
- **Current implementation lineage:** latest implementation/registry correction before this addendum is `e28273b6138286b4ae714dbda9ed728cd62f842d`; the final documentation commit changes the exact head again and requires fresh exact-head CI.
- **Assurance:** the candidate theorem remains BUILD_PENDING until the final-head Lean build passes. TECT-X BLOCKED; theorem acceptance NOT_ACCEPTED; independent mathematical review and independent reproduction NOT_PERFORMED. No Navier–Stokes result is claimed.
