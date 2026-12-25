# Advanced Intelligence Architecture Roadmap

**Status date:** 2026-12-23  
**Scope:** Evolve IMIA's scientific-analysis, Topological Intelligence Core (TIC), evidence, verification and research-campaign components into a reproducible, independently evaluated scientific discovery architecture.

## Progress-reporting contract

Every roadmap output, PR, milestone and release note must report:
1. **Implementation:** NOT STARTED / IN PROGRESS / IMPLEMENTED.
2. **Validation:** NOT RUN / UNIT-TESTED / INDEPENDENTLY CROSS-CHECKED / BLINDLY EVALUATED / INDEPENDENTLY REPRODUCED.
3. **Evidence:** exact PR, commit, test command, benchmark artifact, dataset version or review record.
4. **Results:** measured values, sample sizes, baselines and uncertainty, where applicable.
5. **Limitations:** what the result does not establish.
6. **Next action:** one concrete action to advance the output.
7. **Owner and last-updated date.**

A merged PR proves code was merged, not scientific validity. A unit test is not independent validation. Never infer missing evidence; report UNKNOWN. Do not mark a capability COMPLETE until its acceptance gate is met.

## Executive capability status

| Capability | Implementation | Validation | Existing evidence | Next gate |
|---|---|---|---|---|
| Scalable persistence algorithms | IN PROGRESS: bounded reference algorithms exist | Small-fixture independent cross-checks; no scale validation | PRs #391–401; GUDHI checks on small, randomized and adversarial Euclidean fixtures | Benchmark optimized backends on versioned larger workloads |
| Point-cloud uncertainty modeling | IN PROGRESS: deterministic coordinate-to-distance, edge and full-Rips bottleneck bounds | Deterministic theorem-based bound under explicit full-filtration assumptions; sampling uncertainty unvalidated | W2.1–W2.3; TIC comparison/stability work #394–395 | Add justified sampling-uncertainty procedures and calibration evaluation |
| Higher-order evidence integration | IMPLEMENTED FOUNDATION | Governance and integration tests; source authenticity/independence not established | PRs #293, #314, #324, #388 | Bind TIC findings to observations, calibration, provenance, claims and proof dependencies |
| Cross-disciplinary structural mapping | IMPLEMENTED FOUNDATION | Receiving-domain checks; mappings remain caller-supplied | PRs #373–375, #385 | Discover mappings and evaluate on held-out domains |
| Causal investigation | IMPLEMENTED SCREENING FOUNDATION | Model/ledger checks; causal identification not validated | PR #295; explicit causal limitations | Add identification algorithms, confounding analysis and intervention evidence |
| Hypothesis evaluation | IMPLEMENTED FOUNDATION | Prediction/evidence workflows; autonomous novelty unproven | PRs #319, #386, #388 | Add evidence acquisition, preregistered falsification and calibrated comparison |
| Formal verification | IMPLEMENTED ASSURANCE FOUNDATION | Lean compilation/audit; theorem synthesis and semantic fidelity remain human-dependent | PRs #263, #278, #294, #300 | Generate proof candidates and verify candidate-to-statement correspondence |
| Autonomous research coordination | IMPLEMENTED ORCHESTRATION FOUNDATION | Campaign API and fail-closed review gates; runners are injected | PRs #330, #386, #388 | Add planner, tool adapters, resource policy, safe execution and closed-loop evaluation |

## Target architecture

Scientific observations → uncertainty-aware representation → topology and structural discovery → evidence/provenance integration → cross-domain and causal reasoning → competing hypotheses → experiment selection → independent empirical/formal verification → governed knowledge update → next research cycle.

Every transition must preserve source references, assumptions, model/configuration digests, uncertainty, counterexamples, execution budgets and the distinction between proposed, tested, supported-in-scope, contradicted-in-scope and verified claims.

## Workstreams and deliverables

### W1 — Scalable persistence algorithms

**Current state:** TIC has finite simplicial homology, persistent homology over GF(2), deterministic Euclidean/Manhattan Vietoris–Rips filtration construction, configurable resource guards, full-dimensional mode, bottleneck comparison and perturbation summaries. This is a reference boundary-matrix/enumeration approach, not a demonstrated large-scale backend.

**Evidence:** PRs #391–395 and #400–401. GUDHI comparisons cover small fixtures, 24 deterministic randomized Euclidean clouds and adversarial cases. These do not establish scale performance or arbitrary metric correctness.

- [x] W1.1 Publish a versioned bounded workload suite: point count, coordinate dimension, Euclidean/Manhattan metric, cutoff fraction, simplex count, raw runtime samples and traced peak Python memory. The scheduled matrix runs both metrics and sparse/full cutoffs on Linux and Windows. This is a reference-backend baseline, not scale validation.
- [x] W1.2 Expand independent GUDHI reference coverage across Euclidean and Manhattan metrics, ambient coordinate dimensions 1–4, and Rips truncation dimensions 1–3, with finite and full cutoffs. The added parameterized matrix is implemented; its CI execution is pending.
- [ ] W1.3 Implement an optimized backend behind a stable interface; retain the reference implementation as a small-input oracle.
- [ ] W1.4 Add sparse reduction, memory-aware filtration construction and bounded parallel execution where benchmarks justify them.
- [ ] W1.5 Compare optimized outputs against independent libraries and reference fixtures; report unsupported cases and discrepancies.
- [ ] W1.6 Publish scaling curves, workload limits and safe failure behavior.

**Acceptance gate:** reproducible larger-workload benchmarks, correctness agreement with independent/reference outputs, documented memory/runtime budgets.

### W2 — End-to-end point-cloud uncertainty

**Current state:** Persistence diagram coordinate-error radii and conservative bottleneck bounds are supported when supplied. Perturbation ensembles summarize observed sensitivity. Unknown uncertainty remains unknown.

- [x] W2.1 Define a versioned typed point-cloud uncertainty contract covering coordinate error bounds, calibration status/reference, instrument and localization metadata, sampling design, missingness, dependence, noise-model declaration and provenance references. Unknown dimensions remain explicit; coordinate bounds are deterministic absolute bounds, not statistical intervals.
- [ ] W2.2 Specify supported noise/distribution assumptions; reject ambiguous declarations.
- [x] W2.3 Propagate deterministic coordinate-error bounds through Euclidean distances, Rips edge filtration values and a full-filtration persistence bottleneck upper bound. The theorem-based bound is `2 * max_i(r_i)`; finite edge cutoffs are explicitly unsupported.
- [x] W2.4 Add a reproducible iid nonparametric bootstrap for declared probability samples explicitly marked simple-random-with-replacement, independent and complete. Retain seed, resample indices, reference diagram and per-replicate bottleneck distances. Other designs fail closed.
- [x] W2.5 Add a versioned fail-closed sampling-uncertainty reporting contract that separates descriptive bootstrap summaries from inferential claims. It emits no confidence interval until coverage/calibration evidence exists.
- [ ] W2.6 Complete known-truth coverage/calibration evaluation on synthetic cases and blinded datasets with independent measurement references. The finite-population evaluator and repeatable CLI are implemented; empirical results and calibration assessment remain pending.

**Acceptance gate:** end-to-end uncertainty provenance, explicit assumptions, calibrated held-out coverage and no silent conversion of missing uncertainty to zero.

### W3 — Higher-order evidence and topology integration

**Current state:** Scientific knowledge graph, evidence registry, claim governance, provenance and campaign infrastructure exist. TIC is not yet fully bound into this chain.

**Evidence:** PRs #293, #314, #324, #388.

- [x] W3.1 Define a versioned TIC finding schema linking observations, dataset, target, filtration parameters, metric, backend, output and uncertainty. Implemented as `imia.tic_finding` with deterministic validation, explicit uncertainty/interpretation states and canonical digests. Structural unit tests added; external reference resolution and scientific semantic validation remain W3.2/W3.3 work.
- [x] W3.2 Add fail-closed TIC finding evidence binding: resolve dataset, observation, source and calibration evidence IDs; verify declared dataset SHA-256; preserve contradiction states. Registry linkage is not source authentication, measurement validation or scientific truth.
- [x] W3.3 Add explicit finding-to-claim/hypothesis links with SUPPORTS, CONTRADICTS, QUALIFIES and ADDRESSES relations; retain competing links and reviewer decisions without changing claim status or evidence.
- [x] W3.4 Represent contradiction, missing evidence, unknown uncertainty and counterexamples as first-class records. PR #449 merged; validation and caller-supplied reference limits are documented.
- [x] W3.5 Add read-only dependency-aware reconciliation across findings, claims, issues and evidence; compare snapshots and flag linked/downstream claims for revalidation when dependency digests change. PR pending CI; no automatic claim/finding mutation.
- [ ] W3.6 Add replay that reconstructs findings from immutable inputs and configuration artifacts.

**Acceptance gate:** auditors can trace findings back to measurements and forward to claims/tests/reviews; changed dependencies trigger revalidation.

### W4 — Cross-disciplinary structural mapping

**Current state:** Explicit source-to-target mappings, compatibility triage, receiving-domain hypotheses, predictions and target-observation assessment exist. Mappings and feature scales are caller supplied.

**Evidence:** PRs #373–375 and #385.

- [ ] W4.1 Define discipline-neutral structural descriptors with domain adapters and unit/scale contracts.
- [ ] W4.2 Generate candidate correspondences without treating similarity as equivalence.
- [ ] W4.3 Score mapping coverage, invariant preservation, incompatibility and uncertainty separately.
- [ ] W4.4 Require receiving-domain predictions and independently sourced target observations.
- [ ] W4.5 Add negative controls, counterexamples and held-out domain pairs to measure false transfer.
- [ ] W4.6 Record expert review, mapping rationale, rejected mappings and scope limits.

**Acceptance gate:** blinded held-out transfer evaluation beats simple baselines where claimed, with domain-stratified false-positive reporting.

### W5 — Causal investigation

**Current state:** Candidate causal-model validation, DAG checks, common-ancestor screening, pathway enumeration, falsifiable hypotheses and counterfactual plans exist. Candidate models and assumptions are supplied; the engine does not establish causal identification.

**Evidence:** PR #295 and experimental design/diagnosis work #297 and #319.

- [ ] W5.1 Add explicit variable, temporal-order, intervention, measurement and causal-assumption contracts.
- [ ] W5.2 Implement documented causal discovery/identification methods only for declared data regimes and assumptions.
- [ ] W5.3 Distinguish confounders, mediators, colliders, selection variables and measurement processes.
- [ ] W5.4 Add sensitivity analysis for unmeasured confounding and model misspecification.
- [ ] W5.5 Connect candidate mechanisms to intervention design and observed outcomes.
- [ ] W5.6 Evaluate recovery on synthetic known causal graphs and independent benchmark datasets.

**Acceptance gate:** method-specific assumptions, known-truth tests, sensitivity analysis, intervention evidence where available and explicit non-identifiability outcomes.

### W6 — Hypothesis evaluation and falsification

**Current state:** Competing supplied hypotheses, prediction comparison, experimental design, research-question generation and evidence-governed campaigns exist. Question generation ranks registered unresolved records; it does not independently discover every research gap.

**Evidence:** PRs #319, #386 and #388.

- [ ] W6.1 Connect structural anomalies, contradictions and uncertainty gaps to candidate explanations.
- [ ] W6.2 Require each hypothesis to declare scope, assumptions, predictions, disconfirming outcomes and required evidence.
- [ ] W6.3 Add calibrated model comparison only when likelihoods/priors and data assumptions are explicit.
- [ ] W6.4 Generate discriminating experiments and estimate information gain with uncertainty and cost.
- [ ] W6.5 Add preregistration, blinded evaluation, negative-result retention and independent replication.
- [ ] W6.6 Measure novelty separately from plausibility and support; heuristic scores are not probabilities.

**Acceptance gate:** prospective/held-out evaluation shows hypotheses produce discriminating predictions and reproducible tests; failures and negative findings are retained.

### W7 — Formal verification and mathematical assurance

**Current state:** Lean artifact compilation, proof registry, axiom audit, dependency fingerprints and human statement-fidelity review are integrated. PR #294 explicitly does not synthesize Lean proofs from candidate relations.

**Evidence:** PRs #263, #278, #294 and #300.

- [ ] W7.1 Define typed interfaces from theory candidates to formal propositions, assumptions and quantifiers.
- [ ] W7.2 Generate candidate formal statements traceable to source claims and model assumptions.
- [ ] W7.3 Generate proof candidates/proof-search tasks; generated code is never itself a proof.
- [ ] W7.4 Compile in a sandboxed, pinned toolchain and audit transitive axioms/dependencies.
- [ ] W7.5 Add machine-checkable translation obligations where feasible and human fidelity review otherwise.
- [ ] W7.6 Reproduce accepted proof artifacts in independently provisioned environments.

**Acceptance gate:** kernel-checked proof, reviewed axiom policy, source/statement correspondence, dependency provenance and independent reproduction. A proof establishes only the formal proposition under its assumptions.

### W8 — Autonomous research coordination

**Current state:** Campaign orchestration joins question generation, hypothesis comparison, experiment design, cross-domain transfer, injected execution/review runners, fail-closed TECT checks and persistent history. Caller-supplied review records do not cryptographically authenticate reviewer independence.

**Evidence:** PRs #330, #386 and #388.

- [ ] W8.1 Implement a planner selecting actions from unresolved questions, uncertainty, information gain, feasibility, risk and budget.
- [ ] W8.2 Define typed tool/agent adapters with least-privilege permissions, provenance, timeouts and replay contracts.
- [ ] W8.3 Add resource scheduling, budget enforcement, cancellation and safe recovery.
- [ ] W8.4 Require approval for external, costly, irreversible, sensitive or physical-world actions.
- [ ] W8.5 Make independent review genuinely independent through separated identities/environments and verifiable records.
- [ ] W8.6 Add closed-loop evaluation: compare planned/actual outcomes, update priorities and retain failed/abandoned investigations.
- [ ] W8.7 Add campaign safety, scientific-integrity and audit dashboards.

**Acceptance gate:** bounded end-to-end campaigns reproduce with policy enforcement, independent review, complete provenance, safe stopping and measurable improvement over a non-autonomous baseline.

## Sequenced delivery roadmap

Dates are intentionally not invented. Each phase advances only when its exit gate is met.

| Phase | Focus | Required outputs | Exit gate |
|---|---|---|---|
| P0 — Baseline and contracts | Reconcile implementations and status | Versioned schemas, capability matrix, baseline CI/benchmark report | Reproducible baseline and explicit gaps |
| P1 — Trusted topology engine | W1 + W2 | Optimized backend, workload suite, uncertainty contracts | Correctness and scale gates pass |
| P2 — Evidence-connected topology | W3 | Provenance-bound findings and replay | Traceability and invalidation tests pass |
| P3 — Structural discovery | W4 + W5 | Candidate mapping and causal investigation | Held-out and known-truth evaluation |
| P4 — Scientific explanation | W6 + W7 | Falsifiable hypotheses and formal assurance | Independent empirical/formal checks |
| P5 — Governed autonomy | W8 | Closed-loop planner and execution controls | Bounded independent campaigns reproduce |
| P6 — External scientific evaluation | All workstreams | Blinded multi-domain benchmark and independent report | Predeclared release criteria met |

## Latest output progress — W1.1 benchmark workload matrix

~~~text
Output ID: W1.1
Title: Metric- and cutoff-aware TIC reference benchmark suite
Implementation: IMPLEMENTED
Validation: UNIT-TESTED on the benchmark-matrix commit (full pytest and lint passed); latest comparator-compatibility hardening awaits rerun
Evidence: commits 6c0c39d, 37ec545, 77ab01d, 0395901, 55bdf1c, 06fbaad, 7886d68, 5ef450c; benchmarks/benchmark_tic.py; benchmarks/compare_tic_benchmarks.py; .github/workflows/tic-benchmarks.yml; tests/test_tic_benchmark.py; tests/test_tic_benchmark_comparison.py
Results: No performance result claimed. Workload matrix spans Euclidean/Manhattan and 0.5/1.0 unit-cube diameter cutoffs; raw timing samples and tracemalloc peaks are retained per stage.
Limitations: Workloads remain capped at 32 points and Rips dimension 2; tracemalloc excludes native allocations; uniform synthetic point clouds do not establish scientific utility or large-scale performance.
Risks / blockers: Comparator backward-compatibility and cutoff-integrity follow-up commits are awaiting CI rerun; independent GUDHI job was still in progress at last inspection; no retained benchmark performance artifacts or independently reproduced scale results yet.
Next action: Run tests and inspect scheduled Linux/Windows benchmark artifacts; then add independent reference-output fixtures (W1.2).
Owner: IMIA maintainers
Last updated: 2026-12-23
~~~

## Latest output progress — W1.2 independent reference matrix

~~~text
Output ID: W1.2
Title: Independent TIC filtration and persistence reference coverage
Implementation: IMPLEMENTED (parameterized regression matrix added)
Validation: PENDING (CI has not yet completed on this commit)
Evidence: tests/test_tic_gudhi.py; commit e2d17a88d8aef9d935702684cc0a7d5b9f0318d7; prior GUDHI check passed on commit 18070caf4cad3b4da6fb1b0e8fd2ae706f41c4d3
Results: Adds 24 Euclidean parameter combinations and 24 Manhattan combinations, each checking a finite and full cutoff against independent filtration/persistence references.
Limitations: Six-point deterministic fixtures; coefficients remain GF(2); not a proof for arbitrary inputs or large-scale performance.
Risks / blockers: Latest-head CI pending; prior GUDHI success predates the new parameter matrix.
Next action: Confirm latest GUDHI and full test jobs pass, then begin W1.3 backend design only with benchmark evidence.
Owner: IMIA maintainers
Last updated: 2026-12-23
~~~

## Required progress block for every output

Use this exact reporting structure in PR descriptions, milestone reports and release notes:

~~~text
Output ID:
Title:
Implementation: NOT STARTED | IN PROGRESS | IMPLEMENTED
Validation: NOT RUN | UNIT-TESTED | INDEPENDENTLY CROSS-CHECKED |
            BLINDLY EVALUATED | INDEPENDENTLY REPRODUCED
Evidence: PR / commit / test command / benchmark artifact / dataset version
Results: measured values, sample sizes, baselines and uncertainty
Limitations: what this output does not establish
Risks / blockers:
Next action:
Owner:
Last updated:
~~~

## Release policy

- No scientific claim is promoted solely because a computation completed.
- Similarity is not equivalence; graph adjacency is not causality.
- A proof of a formalization is not proof that it captures the intended scientific claim.
- Hashes establish content integrity relative to retained bytes, not source authenticity.
- Synthetic fixtures are software tests, not scientific validation.
- Report failures, null results, unsupported cases and domain-specific weaknesses.
- Keep laboratory execution disabled until permissions, safety review, budgets and independent validation are explicit.
- Do not publish a single aggregate readiness score that hides critical unvalidated workstreams.

## Immediate next actions

1. Reconcile the roadmap against main and open PRs before each implementation batch.
2. W2.4 iid bootstrap is implemented; latest-head CI run 51422422471 has the test/lint/CLI job passed, while annotation governance, independent GUDHI and Lean jobs are still running. W2.5 now adds a fail-closed reporting contract; no inferential interval is emitted. Next is W2.6 known-truth coverage/calibration evaluation.
3. Define W3.1 in parallel so new TIC outputs are provenance-ready.
4. Deliver each workstream in small PRs with tests, benchmark artifacts, limitations and the required progress block.
5. Update this document whenever a PR merges or a validation gate changes; preserve historical status in PR/release artifacts.


## Latest output progress — W2.1 point-cloud uncertainty contract

~~~text
Output ID: W2.1
Title: Versioned typed measurement-uncertainty declaration for point clouds
Implementation: IMPLEMENTED (contract module and regression tests added)
Validation: IMPLEMENTED independent deterministic perturbation cross-checks in unit tests; CI NOT YET REPORTED
Evidence: src/imia/point_cloud_uncertainty.py; tests/test_point_cloud_uncertainty.py; commits 07494be2ad14b108b59c5bdaa5b5291b8076beb3, 1e32e05d344a75f0cf27a19bdeb148a1cf5da151 and 00f4d070c53337ee624e737395ac7b30fab1cb17
Results: Contract declares point/coordinate shape, units, per-coordinate deterministic absolute-error bounds, calibration state/reference, instrument/localization metadata, sampling design, missingness, dependence, noise model and provenance refs. It classifies uncertainty as unknown/partial/characterized and round-trips through a strict versioned mapping.
Limitations: No uncertainty propagation through distances, filtrations or persistence yet. No distributional inference, bootstrap, confidence interval or calibration claim. A status of characterized means declared fields are present, not that measurements are scientifically trustworthy.
Risks / blockers: CI validation pending. Coordinate bounds currently require the caller to supply one bound per coordinate; unit conversion and covariance propagation are not implemented.
Next action: Validate latest-head CI, then connect the contract to TIC filtration/persistence outputs without treating bounds as standard errors.
Owner: IMIA maintainers
Last updated: 2026-12-23
~~~


## Latest output progress — W2.2 deterministic distance and edge bounds

~~~text
Output ID: W2.2
Title: Conservative coordinate-error propagation to Euclidean distances and Rips edges
Implementation: IMPLEMENTED (distance intervals, edge filtration intervals and threshold classification)
Validation: NOT RUN on the current head
Evidence: src/imia/tic_uncertainty.py; tests/test_tic_uncertainty.py; commits c0a26f2530f8af6f7fc3fbaff639782b8dddcf23, d36e79994b33349d07889e298ba85535ac2a6fac and 3c8232e0b0e8dbefb320f6e63a9926be1297e891
Results: For each pair, the observed Euclidean distance d-hat is bounded by max(0, d-hat-r_i-r_j) and d-hat+r_i+r_j, where each r is the Euclidean norm of that point's coordinate-wise absolute-error bounds. Rips edge values inherit these distance bounds. A threshold classifier distinguishes definitely present, possibly present and absent edges.
Limitations: Deterministic worst-case bounds only. No probabilistic model, covariance, bootstrap, confidence interval, persistence-diagram interval or homology stability claim. Unknown coordinate bounds return unknown edge results rather than zero-width intervals. The API is an analysis helper and does not yet alter the existing TIC persistence pipeline.
Risks / blockers: CI pending. A seeded test samples 2,000 perturbed point pairs across dimensions 1–4 plus 100 perturbed three-point clouds; these are regression checks, not an exhaustive proof. Assumptions require each true coordinate to lie within its declared bound; bounds are in the single declared coordinate unit. Non-Euclidean metrics and higher-simplex filtration summaries are not covered.
Next action: Cross-check distance and edge classifications against independently sampled perturbations; then design a justified route from filtration bounds to persistence stability summaries.
Owner: IMIA maintainers
Last updated: 2026-12-23
~~~


## Latest output progress — W2.3 persistence-level deterministic stability bound

~~~text
Output ID: W2.3
Title: Deterministic coordinate-error to Vietoris–Rips persistence bottleneck bound
Implementation: IMPLEMENTED (theorem-based bound helper and regression tests added)
Validation: NOT RUN on the latest head; CI result not yet available
Evidence: src/imia/tic_uncertainty.py::vietoris_rips_persistence_stability_bound; tests/test_tic_uncertainty.py; docs/EVIDENCE_AND_UNITS.md; commits d10da232789abb4a348fc02700b90f814aca2a0b, 31ea030e0217533f257634e6f325c48b6aef5d58, 649408f84402c2878d62a51997e13cbaaf3cdc0a, 6a51028fe4803188419f2e7495ce60935c2274fd and 11c52c2138ec1104141baba2b1976ce3d43c47f4
Results: For each point i, r_i is the L2 norm of its coordinate-wise absolute-error vector. With epsilon=max_i(r_i), the identity correspondence bounds d_GH by epsilon; Vietoris–Rips stability gives bottleneck distance <=2*epsilon in each homological dimension. The helper also reports the induced pairwise-distance change bound 2*epsilon. Unknown bounds remain unknown.
Limitations: Applies only to the same indexed vertices, valid deterministic coordinate bounds, unchanged Euclidean metric and coefficient field, and a full untruncated Rips filtration. Finite edge cutoffs are rejected because censored deaths can appear as artificial essential classes. No statistical confidence, sampling uncertainty, calibration, or measurement validity is established; the bound is not yet injected into the existing persistence execution pipeline.
Risks / blockers: Latest-head tests/lint and independent GUDHI checks have not yet been reported. Mathematical guarantee is conditional on the stated correspondence and full-filtration assumptions.
Next action: Run latest-head CI, then implement W2.4 only with a declared sampling design and reproducible resampling protocol.
Owner: IMIA maintainers
Last updated: 2026-12-23
~~~


## Latest output progress — W2.4 reproducible iid sampling bootstrap

~~~text
Output ID: W2.4
Title: Reproducible bootstrap sensitivity analysis for Vietoris–Rips persistence
Implementation: IMPLEMENTED (restricted iid bootstrap helper, explicit sampling-scheme contract, regression tests and documentation added)
Validation: UNIT-TESTED — CI run 51421475782 test job passed: 928 passed, 20 skipped, 24 subtests passed; independent GUDHI reference job passed. Lean formal job remains in progress.
Evidence: src/imia/point_cloud_uncertainty.py; src/imia/tic_uncertainty.py::bootstrap_vietoris_rips_persistence; tests/test_point_cloud_uncertainty.py; tests/test_tic_uncertainty.py; docs/EVIDENCE_AND_UNITS.md; commits 871981048c3477cb15e1b2c381e598d5fff9b2e5, b9111c1701d27b0b99c27ec7b3c12f47df258728, 8cb85d5dd6fcdad1701c24a14494d8cab41b9a6d and 9d491753219eeaaf0bc7b8c57b927700d5a82358
Results: Seeded row-wise bootstrap with replacement; retains original row indices for every replicate, reference persistence diagram, per-replicate bottleneck distances and finite/infinite counts. Reports descriptive q2.5/median/q97.5 over finite distances. The reference implementation caps replicates at 2,000 and defaults to 200; the Rips simplex dimension defaults to 2, with homology dimensions below that cap reported.
Limitations: Supports only probability sampling explicitly declared simple_random_with_replacement, independent observations and no missingness. Empirical quantiles are not confidence intervals and no coverage is claimed. Does not include coordinate measurement error, finite-population correction, stratified/cluster/systematic designs, dependence, missingness mechanisms or population-level topology. Replaying row indices requires retaining the original ordered point cloud.
Risks / blockers: Latest-head tests/lint and persistence/GUDHI cross-checks are pending. The procedure is conditional on the declared iid sampling model; metadata declaration alone does not prove that model is correct.
Next action: Validate latest-head CI and add W2.5 only after a coverage-justified inferential procedure and simulation protocol are specified.
Owner: IMIA maintainers
Last updated: 2026-12-23
~~~


## Latest output progress — W2.5 inferential reporting guard

~~~text
Output ID: W2.5
Title: Versioned fail-closed reporting for sampling uncertainty
Implementation: IMPLEMENTED (bootstrap results now include imia.sampling-uncertainty-report.v1)
Validation: NOT YET RUN on the W2.5 branch
Evidence: src/imia/tic_uncertainty.py::bootstrap_vietoris_rips_persistence; tests/test_tic_uncertainty.py; docs/EVIDENCE_AND_UNITS.md; commits fad63b1cf99081d5fcee533de99f8f19582c0ece, 6814c8201eb804c7ac58d1c14be3a1cd62aa5cc8 and 99b827ac89f717364d7c806999f1ab2e3ce4c183
Results: Reporting separates finite empirical summaries and finite/infinite replicate counts from inferential status. It explicitly returns inferential_status=not_established, confidence_interval=null and coverage_evidence=null.
Limitations: No confidence interval or coverage guarantee is implemented. Empirical quantiles remain descriptive only. This is a reporting guard, not a statistical calibration method.
Risks / blockers: The guard does not independently verify the declared sampling design or validate the bootstrap's suitability for a population estimand.
Next action: W2.6 known-truth simulation and calibration evaluation; only consider inferential intervals if predeclared coverage criteria are met.
Owner: IMIA maintainers
Last updated: 2026-12-23
~~~


## Latest output progress — W2.6 known-truth bootstrap coverage evaluator

~~~text
Output ID: W2.6
Title: Known-truth coverage diagnostics for iid Rips persistence bootstrap
Implementation: EVALUATOR AND EXTENDED SYNTHETIC DIAGNOSTIC IMPLEMENTED; CALIBRATION OBJECTIVE OPEN.
Validation: PR #432 CI run 51424727186 passed all jobs. Extended diagnostic CI run 51425409384 passed all jobs: Ruff/main test job, independent GUDHI reference, annotation-governance and Lean formal build. The extended 50-trial × 100-replicate diagnostic and artifact upload completed successfully.
Evidence: PR #432 merged; PR #434 merged; src/imia/tic_bootstrap_validation.py; benchmarks/evaluate_tic_bootstrap_coverage.py; tests/test_tic_bootstrap_validation.py; docs/W2_6_EXTENDED_COVERAGE_PROTOCOL.md; docs/W2_6_EXTENDED_COVERAGE_RESULTS.md; CI run 51425409384; artifact tic-bootstrap-extended-coverage (ID 17702165980, retained until 2027-03-23).
Results: Predeclared seed 2026122302; three finite 12-point populations; sample sizes 6 and 9; 50 Monte Carlo trials per cell; 100 bootstrap replicates per trial; nominal empirical radius quantile 95%. Coverage: circle 48% (24/50; Wilson MC 95% interval 34.8%–61.5%) at n=6 and 54% (27/50; 40.4%–67.0%) at n=9; two compact clusters 92% (46/50; 81.2%–96.8%) at both n=6 and n=9; rectangular grid 88% (44/50; 76.2%–94.4%) at n=6 and 90% (45/50; 78.6%–95.7%) at n=9. Two circle n=6 trials had unavailable radii due to infinite bootstrap distances and counted as uncovered; no other cell had unavailable radii.
Interpretation: Circle undercoverage persists and is substantial for this tested finite population. The other two geometries are closer to nominal but remain below 95% in point estimates. Wilson intervals quantify Monte Carlo uncertainty in coverage proportions only. This is evidence against treating the current resample-to-observed empirical radius as a generally calibrated 95% confidence radius in this setting; it is not a universal theorem or real-world calibration.
Limitations: Finite synthetic populations only; no continuous-population or real-data guarantee. Bootstrap radii remain empirical diagnostics, not validated confidence intervals. The Wilson interval is not uncertainty for persistence diagrams. Coordinate measurement error, dependence, stratification, missingness and finite-population corrections are not modeled.
Risks / blockers: Resample-to-observed distances may fail to bound observed-to-population discrepancy because resampling cannot recover omitted population locations and duplicate sampled rows can alter Rips topology. This is a plausible mechanism requiring further tests, not established causality. Held-out geometries and independent measurement-reference datasets remain required.
Next action: Compare alternative uncertainty procedures on predeclared held-out geometries, retain all failures, and evaluate independent measurement-reference datasets before making any inferential or scientific calibration claim.
Owner: IMIA maintainers
Last updated: 2026-12-23
~~~
Output ID: W2.6
Title: Known-truth coverage diagnostics for iid Rips persistence bootstrap
Implementation: IN PROGRESS (finite synthetic-population evaluator merged in PR #432; extended diagnostic protocol and CI run added in follow-up PR #434)
Validation: PR #432 CI run 51424727186 completed successfully: Ruff, 938 tests (20 skipped; 24 subtests), CLI smoke, known-truth diagnostic, independent GUDHI reference, annotation-governance and Lean formal build all passed. PR #434 extended diagnostic CI run 51425409384 is IN PROGRESS.
Evidence: PR #432 (merged); src/imia/tic_bootstrap_validation.py; benchmarks/evaluate_tic_bootstrap_coverage.py; tests/test_tic_bootstrap_validation.py; docs/W2_6_EXTENDED_COVERAGE_PROTOCOL.md; PR #434; PR #432 CI run 51424727186; original artifact 17701722722 (90-day retention); extended CI run 51425409384.
Results: Initial 10-trial × 30-replicate diagnostic (three finite 12-point populations, sample sizes 6 and 9) reported nominal-95% empirical coverage: circle 30% (n=6), 80% (n=9); two clusters 100% (n=6), 80% (n=9); grid 80% (n=6), 100% (n=9). Wilson 95% Monte Carlo intervals were wide. Extended protocol fixes 50 trials × 100 bootstrap replicates per cell, seed 2026122302, same six scenario/sample-size cells and same coverage definition; results are pending CI.
Limitations: Initial rates are preliminary and do not establish 95% calibration. Wilson intervals quantify Monte Carlo error in the empirical coverage proportion, not uncertainty in persistence diagrams. Infinite bootstrap distances yield no finite radius and count as uncovered. Synthetic finite-population results do not establish continuous-population or real-world scientific coverage. No coordinate measurement-error propagation or dependent-design support.
Risks / blockers: The current bootstrap radius must not be promoted as a confidence interval. Resample-to-observed distance may not upper-bound observed-to-population discrepancy, particularly with small samples, duplicate resampled points and omitted geometric regions; this is a hypothesis to test, not a proven explanation. Held-out geometries and independent measurement-reference datasets remain required.
Next action: Complete the extended run, publish every cell and failure, then compare any alternative procedure only on predeclared held-out scenarios.
Owner: IMIA maintainers
Last updated: 2026-12-23
~~~
Output ID: W2.6
Title: Known-truth coverage diagnostics for iid Rips persistence bootstrap
Implementation: IN PROGRESS (finite synthetic-population evaluator, CLI, tests and documentation added)
Validation: UNIT-TESTED and SYNTHETICALLY EVALUATED on CI run 51424496056: Ruff passed; 938 passed, 20 skipped, 24 subtests passed; CLI smoke and 10-trial × 30-replicate diagnostic passed. Independent GUDHI and annotation-governance jobs passed. Lean formal check remains in progress.
Evidence: src/imia/tic_bootstrap_validation.py; benchmarks/evaluate_tic_bootstrap_coverage.py; tests/test_tic_bootstrap_validation.py; docs/EVIDENCE_AND_UNITS.md; CI run 51424496056; artifact tic-bootstrap-known-truth-coverage (artifact ID 17700487841, retained 90 days); branch roadmap/w2-6-known-truth-coverage.
Results: For each of three finite 12-point populations and sample sizes 6 and 9, 10 Monte Carlo samples were drawn with replacement; each sample used 30 bootstrap replicates. Empirical coverage at the nominal 95% radius was: circle 30% (n=6), 80% (n=9); two clusters 100% (n=6), 80% (n=9); grid 80% (n=6), 100% (n=9). Wilson 95% Monte Carlo intervals were wide: 30% [10.8%, 60.3%]; 80% [49.0%, 94.3%]; 100% [72.2%, 100%]. No unavailable radii occurred in these six cells.
Limitations: Ten trials per cell are only a preliminary diagnostic and do not estimate long-run coverage precisely. Circle undercoverage (30% and 80%) is a warning; these results do not establish 95% calibration. The evaluator tests only finite synthetic populations and the declared iid with-replacement design. Wilson intervals quantify Monte Carlo error in estimated coverage, not confidence in persistence diagrams. Infinite bootstrap distances yield no finite radius and count as uncovered. No real-world calibration, continuous-population guarantee, coordinate measurement-error propagation or dependent-design support.
Risks / blockers: The observed undercoverage means the current bootstrap radius must not be promoted as a confidence interval. Broader, preregistered scenario grids and independent measurement-reference datasets are still needed. Coverage is conditional on scenarios, sample sizes, simplex cap and bootstrap settings; scenario diversity and independent review are still required.
Next action: Run CI and a predeclared benchmark grid, report coverage by scenario and sample size, investigate undercoverage, and retain all failures before considering any inferential interval.
Owner: IMIA maintainers
Last updated: 2026-12-23
~~~


## Latest output progress — W2.7 held-out alternative comparison harness

~~~text
Output ID: W2.7
Title: Held-out comparison of iid bootstrap, m-out-of-n subsampling and delete-one jackknife Rips persistence radii
Implementation: IN PROGRESS (deterministic 16-point held-out geometries, candidate evaluators, trial-level reporting, CLI and CI smoke test added)
Validation: NOT YET RUN on this branch; reproducibility and input-validation tests added
Evidence: PR #437 merged protocol; src/imia/tic_bootstrap_alternatives.py; tests/test_tic_bootstrap_alternatives.py; benchmarks/evaluate_tic_bootstrap_alternatives.py; .github/workflows/tic-benchmarks.yml
Results: Four predeclared 16-point geometries (ellipse, 4×4 grid, separated clusters, crescent arc); sample sizes default to 8 and 12; full protocol defaults to 200 trials per cell and 500 resamples per stochastic trial, seed 2026122307. All candidates share trial samples and exact finite-population persistence diagrams. The m-out-of-n comparator uses m=floor(0.8n) without scaling; jackknife reports empirical-quantile and maximum delete-one distances.
Limitations: No held-out full-protocol results yet. Candidate radii are descriptive only; Wilson intervals quantify Monte Carlo uncertainty in coverage rates, not persistence-diagram uncertainty. Synthetic finite populations do not establish real-world calibration. Any non-finite/unavailable radius counts as uncovered.
Risks / blockers: Full 4×2×200×500 protocol may be computationally expensive; the PR CI smoke test is deliberately small and is not a substitute for the predeclared evaluation. No candidate may be selected or described as a calibrated 95% confidence procedure from this suite alone.
Next action: Run and inspect the full predeclared held-out evaluation, publish every scenario/sample-size/method cell and failures, then seek independent measurement-reference validation.
Owner: IMIA maintainers
Last updated: 2026-12-23
~~~


## Latest output progress — W2.7 validation and reproducible full-run entry point

~~~text
Output ID: W2.7-validation
Title: Harden held-out alternative evaluator and add dedicated smoke/full evaluation workflow
Implementation: COMPLETE IN BRANCH (finite-coordinate and filtration-limit validation, report schema version 1.0.0, per-method radius distribution summaries, regression tests, pull-request smoke and manually dispatched full protocol workflow)
Validation: Awaiting PR CI; full 200-trial × 500-replicate evaluation has not yet been run
Evidence: src/imia/tic_bootstrap_alternatives.py; tests/test_tic_bootstrap_alternatives.py; .github/workflows/w2-7-heldout-evaluation.yml
Results: PRs use a deliberately small smoke run; workflow_dispatch defaults to the predeclared sample sizes 8 and 12, 200 trials per cell, 500 stochastic resamples per trial, and master seed 2026122307. JSON artifact retained for 90 days.
Limitations: The smoke run is engineering validation only. Full held-out results and all per-cell outcomes remain outstanding. Candidate radii remain descriptive and are not calibrated confidence procedures.
Risks / blockers: Full evaluation may take several hours; workflow timeout is six hours. No method may be selected from smoke-test outcomes.
Next action: Trigger the dedicated workflow manually at its predeclared defaults, download the JSON artifact, audit all method/scenario/sample-size cells and failures, and publish a results report without tuning on held-out outcomes.
Owner: IMIA maintainers
Last updated: 2026-12-23
~~~


## Latest output progress — W3.2 TIC finding evidence binding

~~~text
Output ID: W3.2
Title: Resolve TIC findings against the campaign evidence registry
Implementation: IMPLEMENTED IN BRANCH (evidence-linkage validator, dataset digest check, calibration-reference handling, regression tests and roadmap update)
Validation: NOT YET RUN — PR CI evidence is pending.
Evidence: src/imia/tic_finding_evidence.py; tests/test_tic_finding_evidence.py; integration with CampaignEvidenceRegistry and EvidenceRecord.
Results: The validator resolves dataset, observation, source and optional calibration IDs against the registry; requires those references to be included in the finding evidence_refs; checks dataset metadata sha256/content_sha256 against the finding's dataset_sha256; returns resolved evidence-record digests and unresolved references. Contradiction status is retained without promotion.
Limitations: Evidence-record digests are content identity, not authentication. Dataset digest checking only compares declared metadata; it does not independently read/hash dataset bytes. Measurement validity, calibration adequacy, source authenticity, claim support and scientific truth remain unestablished.
Risks / blockers: CI has not yet run on this branch. Dataset metadata conventions must be populated by upstream ingestion; absent or mismatched digests fail closed.
Next action: Run CI, review failures and integrate the validator into the finding ingestion/replay path after its interface is accepted.
Owner: IMIA maintainers
Last updated: 2026-12-23
~~~


## Latest output progress — W3.3 non-promoting finding-to-claim linkage

~~~text
Output ID: W3.3
Title: Explicit TIC finding links to claims and candidate hypotheses
Implementation: IMPLEMENTED IN BRANCH (versioned link registry, relation types, review records, stale-finding digest detection, serialization and tests)
Validation: CI PASSED after merge; PR #450 head 7e8f0b3de94959398456979399bd273f233d772f; all 10 reported checks completed successfully.
Evidence: src/imia/tic_claim_links.py; tests/test_tic_claim_links.py; docs/TIC_CLAIM_LINKS_V1.md.
Results: Findings can be linked to registered ProofRegistry claims (including PROPOSED candidate hypotheses) as SUPPORTS, CONTRADICTS, QUALIFIES or ADDRESSES. Links start PENDING_REVIEW and can be reviewed as ACCEPTED, REJECTED or NEEDS_MORE_EVIDENCE. Competing relations are retained. Claim status, claim evidence IDs and ProofRegistry are not mutated.
Limitations: Link acceptance is not claim acceptance or proof. Review artifacts are referenced, not authenticated. The module does not assess evidence quality, logical entailment, causal relevance or scientific truth.
Risks / blockers: Latest-head CI has not run. The registry is an in-memory data structure; durable append-only storage and concurrency controls are outside this milestone.
Next action: Run CI, then add first-class contradiction/counterexample records and dependency-aware revalidation.
Owner: IMIA maintainers
Last updated: 2026-12-23
~~~


## Latest output progress — W3.4 explicit research issue records

~~~text
Output ID: W3.4
Title: First-class contradiction, counterexample, missing-evidence and uncertainty records
Implementation: IMPLEMENTED IN BRANCH (typed records, schema validation, reference checks, lifecycle states, serialization, resolution-plan output and regression tests)
Validation: NOT YET RUN — PR CI pending.
Evidence: src/imia/tic_research_issues.py; tests/test_tic_research_issues.py; docs/TIC_RESEARCH_ISSUES_V1.md.
Results: Issue records distinguish contradiction, candidate counterexample, missing evidence and uncertainty. The registry validates finding/claim/evidence references against caller-supplied identifier sets, preserves unresolved references, and emits non-mutating resolution plans listing requested evidence and criteria.
Limitations: A counterexample record does not prove a claim false. Uncertainty labels are not calibrated probabilities. Review-record references are not authenticated. No claim or finding is automatically promoted or mutated.
Risks / blockers: CI not yet observed. Caller-supplied identifier sets must be sourced from current registries; this module does not load or authenticate those registries itself.
Next action: Run CI and integrate issue validation with a unified finding/claim/evidence snapshot and dependency-aware revalidation.
Owner: IMIA maintainers
Last updated: 2026-12-23
~~~


## Latest output progress — W3.5 TIC evidence-state reconciliation

~~~text
Output ID: W3.5
Title: Unified read-only reconciliation of TIC findings, claims, issues and evidence
Implementation: IMPLEMENTED IN BRANCH (deterministic reconciliation snapshot, registry/reference validation, conflict detection, dependency digest comparison, downstream revalidation impact, tests and schema documentation)
Validation: NOT YET RUN — PR CI pending.
Evidence: src/imia/tic_reconciliation.py; tests/test_tic_reconciliation.py; docs/TIC_RECONCILIATION_V1.md.
Results: The reconciler checks finding evidence bindings, finding-to-claim links and research-issue references against current registries. It detects claims carrying both SUPPORTS and CONTRADICTS relations. With a prior snapshot, it identifies added, removed or changed evidence/finding/claim digests and flags linked claims plus downstream ProofRegistry dependents for revalidation.
Limitations: Reconciliation is read-only and does not resolve conflicts, mutate claims/findings, authenticate evidence or establish scientific truth. Content digests are not authentication. Prior snapshots are caller-supplied and require external retention/governance.
Risks / blockers: The first implementation requires a prior snapshot to identify changes; without one it validates the current state but does not infer historical changes. CI and integration review remain pending.
Next action: Run CI, fix any failures, then connect snapshot retention and revalidation events to the governed campaign lifecycle.
Owner: IMIA maintainers
Last updated: 2026-12-23
~~~

## Latest output progress — W3.6 TIC finding replay

~~~text
Output ID: W3.6
Title: Replay TIC findings from retained inputs and declared execution identity
Implementation: IMPLEMENTED IN BRANCH (fail-closed replay contract, exact dataset-byte digest check, configuration digest check, backend name/version check, output comparison, regression tests and schema documentation)
Validation: NOT YET RUN — PR CI pending.
Evidence: src/imia/tic_replay.py; tests/test_tic_replay.py; docs/TIC_REPLAY_V1.md.
Results: Replay accepts caller-supplied retained dataset bytes, configuration, backend identity and runner. It blocks mismatched dataset/config/backend inputs, reports runner failures, and distinguishes matching output (REPRODUCED) from divergent output (DIVERGED).
Limitations: Artifact retrieval/retention and backend environment installation/authentication remain caller responsibilities. Matching output is computational replay under declared identity, not independent scientific replication, formal proof or scientific truth.
Risks / blockers: Existing TIC findings need provenance.configuration_sha256 to be replayable. The runner must be supplied by a governed backend registry; this milestone does not itself provide that registry.
Next action: Run CI, resolve failures, then integrate replay with immutable artifact storage and campaign lifecycle.
Owner: IMIA maintainers
Last updated: 2026-12-23
~~~


## Latest output progress — W3.7 governed TIC replay retention and backend registry

~~~text
Output ID: W3.7
Title: Governed replay artifact retention, backend environment registry and audit ledger
Implementation: IMPLEMENTED IN BRANCH (reuses the content-addressed Millennium artifact store; adds versioned backend descriptors, verified retained-dataset reads, governed replay orchestration and chained replay audit records)
Validation: NOT YET RUN — PR CI pending.
Evidence: src/imia/tic_replay_governance.py; tests/test_tic_replay_governance.py; docs/TIC_REPLAY_GOVERNANCE_V1.md.
Results: Dataset retention delegates to the existing SHA-256 artifact store. Replay resolves a registered backend descriptor, checks its declared name/version against the finding, verifies and reads the retained dataset, invokes W3.6 replay, and records finding/artifact/configuration/backend/outcome digests in a unique-ID audit chain.
Limitations: Backend descriptors are declarations, not authenticated runtime attestations. Runner selection remains caller-supplied. The audit ledger is in-memory and requires external durable export, access controls and concurrency governance. Hash chains are not tamper-proof. Replay does not establish scientific truth or independent replication.
Risks / blockers: W3.6 merged commit CI had a test job still in progress at the latest check-run snapshot; W3.6 final CI status remains pending confirmation. W3.7 has not yet run CI.
Next action: Run CI, inspect all checks and tests, then add durable audit-ledger persistence and independently authenticated backend attestations only with a defined trust root.
Owner: IMIA maintainers
Last updated: 2026-12-23
~~~


## Latest output progress — W3.8 durable replay audit and trust-root-gated backend attestation

~~~text
Output ID: W3.8
Title: Durable replay audit persistence, rollback checkpoint verification and backend attestation contract
Implementation: IMPLEMENTED IN BRANCH (transactional SQLite ledger, canonical hash-chain verification, independently retained checkpoint comparison, trust-root-gated attestation callback and attested replay wrapper)
Validation: NOT YET RUN — PR CI pending.
Evidence: src/imia/tic_replay_durable.py; tests/test_tic_replay_durable.py; docs/TIC_REPLAY_DURABLE_V1.md.
Results: Replay audit records persist across process restarts. Appends use SQLite BEGIN IMMEDIATE and unique replay IDs. Verification recomputes the chain and can compare record count/head against an independently retained checkpoint. Backend attestation binds a descriptor digest to a configured trust-root ID and requires a caller-supplied signature verifier.
Limitations: SQLite is not tamper-proof. Rollback detection depends on independent retention of trusted checkpoints. Cryptographic verification depends on the injected verifier and trust-root provisioning. A verified descriptor does not prove the runner executed the attested binary. No key revocation, hardware attestation or trusted timestamping.
Next action: Run CI, inspect all checks, and add a defined production trust-root/key-rotation policy before relying on backend attestations.
Owner: IMIA maintainers
Last updated: 2026-12-23
~~~


## Latest output progress — W3.10 adaptive open-ended research orchestration

~~~text
Output ID: W3.10
Title: Adaptive open-ended research orchestration
Implementation: IMPLEMENTED IN BRANCH (deterministic priority queue, cumulative budget with concurrent reservations, actual-cost reconciliation, task lifecycle, parent-child lineage, outcome-note retention, preservation of failed outcomes and follow-up task generation)
Validation: NOT YET RUN — PR CI pending.
Evidence: src/imia/adaptive_research.py; tests/test_adaptive_research.py; docs/ADAPTIVE_RESEARCH_ORCHESTRATION_V1.md.
Results: Research tasks can be selected deterministically by priority and insertion order. Running tasks reserve estimated budget to prevent concurrent oversubscription; completion reconciles the reservation against actual cost. Failed or contradictory outcomes can generate new queued investigations while preserving their epistemic status and outcome notes. Failed tasks remain in the plan. Budget, duplicate-ID and parent-reference checks are explicit.
Limitations: The module schedules tasks but does not execute experiments, generate suggestions autonomously, authenticate evidence or establish scientific truth. Follow-up suggestions are caller-supplied. W3.9 remains a separate unmerged draft and is not imported by this module.
Next action: Run CI, then connect task generation to hypothesis/experiment adapters and integrate the W3.9 policy after its merge and API review.
Owner: IMIA maintainers
Last updated: 2026-12-23
~~~


## Latest output progress — W3.9 open-ended research independence and evidence-governed discovery boundary

~~~text
Output ID: W3.9
Title: Open-ended research independence and evidence-governed discovery boundary
Implementation: IMPLEMENTED IN BRANCH (typed research requests, separate operational and epistemic decisions, explicit resource/approval policy, fail-closed action registry, regression tests and schema documentation)
Validation: NOT RUN — PR CI has not yet completed.
Evidence: src/imia/open_research_policy.py; tests/test_open_research_policy.py; docs/OPEN_RESEARCH_POLICY_V1.md.
Results: Internal exploration, hypothesis generation, competing theories, experiment design, internal experiments, contradiction investigation, cross-domain search and hypothesis revision are not blocked by UNKNOWN, UNVERIFIED, HYPOTHESIZED or CONTRADICTED_BY_EVIDENCE states. Knowledge promotion has a separate supported-evidence gate. Resource limits and approval requirements for external, sensitive, irreversible and physical-world actions remain independent controls. Unregistered action types fail closed.
Limitations: This is a policy contract, not a runtime sandbox or enforcement broker. It relies on caller-declared action effects, costs and evidence states; it does not authenticate evidence or establish scientific truth.
Next action: Run CI, then integrate this policy with campaign planning and execution adapters without making evidence acceptance a prerequisite for exploration.
Owner: IMIA maintainers
Last updated: 2026-12-23
~~~


## Latest output progress — W3.10 autonomous open-ended research orchestration

~~~text
Output ID: W3.10
Title: Policy-governed adaptive research-question, hypothesis, experiment and follow-up orchestration
Implementation: IMPLEMENTED IN BRANCH (W3.9-gated adapters, stage-level question expansion, request-specific approvals, strict JSON output snapshots, immutable hash-linked event snapshots, per-session question-limit extension, negative/failure retention)
Validation: CODE-COMMIT CI PASSED on da1056662905817906b7a8969da45380dcb1791c: full Python suite 1,101 passed, 20 skipped, 24 subtests passed; M51 equivalence checks, ResearchOS assurance integration, Lean identity obligation, polynomial representation equivalence and canonical polynomial coefficient workflows all passed. The branch was then reconstructed directly on main as a0f26dd5b7873d9661caab93afd9d1bed6d09837 to remove stale W3.9 ancestry; latest-head ResearchOS assurance and real-Lean replay workflows were still running at the latest inspection.
Evidence: src/imia/open_ended_research_orchestrator.py; tests/test_open_ended_research_orchestrator.py; docs/W3_10_AUTONOMOUS_OPEN_ENDED_RESEARCH_ORCHESTRATION.md; PR #460.
Results: Exploration and hypothesis stages can queue explicit follow-up questions. Contradiction descriptions remain retained findings unless an adapter emits an explicit question field. Exact approval IDs bind authorization to a session, question occurrence and action; action-name-only approval is rejected. Audit events snapshot payloads before digesting. A reached question cap is explicit and can be extended without discarding queued work.
Limitations: No LLM, literature crawler, external data connector, production experiment engine, runtime sandbox, durable database, authenticated approval service, or independent execution environment is supplied. Adapter outputs are not independently validated. New-evidence references are caller supplied. Hash-linked in-memory history is not durable tamper-proof storage. This is orchestration infrastructure, not proof, scientific truth, or demonstrated autonomous discovery.
Next action: Inspect latest PR-head CI and resolve any remaining failures before integrating configured model/retrieval/experiment adapters and evaluating adaptive research performance on preregistered benchmarks.
Owner: IMIA maintainers
Last updated: 2026-12-23
~~~

## Advanced intelligence integration — W25–W27

These workstreams extend the existing W1–W8 scientific discovery roadmap. They are additive and reuse the ScientificKnowledgeGraph, ResearchEventStore, experiment-design, and research-planning foundations. The first implementation slice is proposed on branch `feat/w25-27-scientific-memory-active-learning-adaptive-reasoning`; CI and independent evaluation remain pending until the PR head is tested.

### W25 — Scientific Memory and Knowledge Evolution

**Objective:** Preserve the evolution of scientific investigations as durable, queryable, append-only records.

- [x] W25.1 Add typed memory records for discoveries, hypotheses, experiments, outcomes, decisions, theory revisions and counterexamples.
- [x] W25.2 Preserve evidence references, parent-record lineage and explicit supersession links.
- [x] W25.3 Persist records through the ResearchOS SQLite append-only hash-chain event store.
- [x] W25.4 Reject duplicate IDs, unknown parent records and unknown supersession targets.
- [x] W25.5 Verify stored event history and report record counts without interpreting scientific truth.
- [x] W25.6 Add derived exact-field retrieval indexes for record type, evidence dependency, parent lineage and supersession; reject stale index snapshots by checking the current verified event-chain head. Concept/domain semantic retrieval remains outstanding.
- [x] W25.7 Add deterministic controlled export/import bundles with schema-version checks, record-count and SHA-256 integrity validation, ordered lineage validation, empty-target import, and post-import event-chain verification. This is a v1 bundle contract; no historical format migration is claimed until a prior bundle version exists.
- [ ] W25.7a Add explicit migration adapters when a subsequent bundle/record schema version is introduced; preserve immutable source events and migrate through a versioned projection rather than rewriting history.
- [ ] W25.7b Operational drill implementation merged in PR #692 (merge `f7c282322bbaefa4da9246a316330ee8f99f61fd`): SQLite backup API, retained-backup SHA-256, fresh-path restore, SQLite integrity checks, event-chain/head comparison, record-order/content and rebuilt-index comparison, fail-closed path/session handling. CI passed on tested head `5e69041df946dd69cc88ad11b8f3c789a2cf91de`; independent operational execution against a separately retained real backup remains pending. Fixture tests are not the operational drill. Evidence: `src/imia/scientific_memory_recovery.py`, `tests/test_scientific_memory_recovery.py`, `docs/W25_7B_SCIENTIFIC_MEMORY_RECOVERY_DRILL.md`. No authenticity or scientific-truth claim.
- [x] W25.8 Add conflict-preserving synthesis across competing hypotheses/theory revisions. The read-only synthesis view retains every selected record (including superseded records), accepts only explicit caller-declared relation edges, exposes per-theory/shared evidence references, and never infers contradictions, mutates history or changes claim status. Unit tests cover preservation, invalid IDs/relations and non-theory records. Semantic contradiction discovery and expert adjudication remain future work.

**Acceptance gate:** fresh-process reconstruction yields the same ordered memory and verified lineage; tampering, truncation, duplicate IDs and invalid references fail closed; contradictions and negative results remain retrievable. Storage integrity does not authenticate evidence or establish truth.

### W26 — Active Learning and Experimental Intelligence

**Objective:** Recommend experiments that are expected to reduce uncertainty among explicitly represented competing hypotheses.

- [x] W26.1 Define finite-hypothesis priors and per-experiment outcome likelihood contracts.
- [x] W26.2 Compute predictive outcome probabilities and expected posterior entropy.
- [x] W26.3 Rank experiments by expected information gain with explicit cost and risk penalties.
- [x] W26.4 Enforce feasibility, cost and risk filters; preserve per-outcome posterior calculations.
- [x] W26.5 Label recommendations as not executed and preserve caller-supplied model assumptions.
- [x] W26.6 Add scenario-based prior and likelihood sensitivity analysis with recommendation/selection frequency, rank stability and information-gain ranges. Scenarios are declared sensitivity cases, not probabilistic confidence intervals.
- [x] W26.7 Merged in PR #693 (merge `e379127e9a1fb24050ee2c535a4e4fb3028c0b77`); all 13 checks passed on exact tested head `09e230af1435a13cb256fedb3a1d4f72eccd0c51`. Adds content-digested protocol contracts, recommendation-bound execution receipts, blinded outcome commitments, payload verification and an append-only in-memory custody chain. Durable custody, trusted timestamps, authenticated executor identity, enforced analyst/custodian separation and measurement validation remain out of scope. Evidence: `src/imia/experiment_custody.py`, `tests/test_experiment_custody.py`, `docs/W26_7_PREREGISTERED_EXPERIMENT_CUSTODY.md`.
- [ ] W26.8 Implementation added on branch `feat/w26-8-heldout-active-learning-evaluation`: held-out case evaluator, expected-versus-realized entropy reduction, paired baseline deltas, domain stratification, train/test ID overlap guard and negative pointwise gain retention. CI and benchmark data evaluation pending. The evaluator is infrastructure, not a completed empirical benchmark. Evidence: `src/imia/w26_8_evaluation.py`, `tests/test_w26_8_evaluation.py`, `docs/W26_8_HELD_OUT_ACTIVE_LEARNING_EVALUATION.md`.
- [ ] W26.9 Add sequential budget-aware experiment portfolios with explicit stopping rules and human authorization.

**Acceptance gate:** on preregistered held-out cases, recommendations improve realized uncertainty reduction or decision utility over declared baselines; calibration, sensitivity, cost and risk are reported. Expected information gain is conditional on supplied priors and likelihoods, not a guarantee of discovery.

### W27 — Adaptive Scientific Reasoning

**Objective:** Compare competing scientific or mathematical models against shared observed cases and retain uncertainty when evidence is insufficient.

- [x] W27.1 Define versioned model-comparison input contracts with explicit priors, case IDs, outcome distributions and observations.
- [x] W27.2 Score predictions with mean log loss and multiclass Brier score.
- [x] W27.3 Compute model posterior weights conditional on supplied priors and case-independence assumptions.
- [x] W27.4 Require identical evaluation case sets and consistent observed outcomes across candidate models.
- [x] W27.5 Reject observed sequences assigned zero probability by every candidate.
- [ ] W27.6 Add proper-score calibration diagnostics, uncertainty intervals and stratified subgroup evaluation.
- [ ] W27.7 Add model criticism, residual/contradiction analysis and counterexample generation.
- [ ] W27.8 Add explicit reasoning revisions linked to new evidence and immutable memory records.
- [ ] W27.9 Evaluate adaptive revisions against frozen baselines on prospective, blinded cases.

**Acceptance gate:** prospective evaluation demonstrates improved predictive performance or better-calibrated uncertainty against frozen baselines, with no leakage and independently reviewed outcome custody. Model ranking and posterior weights do not prove a model true or establish causality.

### Integrated W25–W27 research loop

1. W25 retrieves and preserves prior hypotheses, evidence, experiments, negative outcomes and theory revisions.
2. W27 compares candidate explanations against the same admissible observations and reports predictive uncertainty.
3. W26 selects a potentially discriminating next experiment using declared priors, likelihoods, cost and risk.
4. ResearchOS records the authorized execution and resulting evidence as append-only events.
5. Independent verification and TECT governance determine whether any claim state may change.
6. W25 appends the new outcome and its lineage; prior records remain unchanged.

**Human-control boundary:** the initial engines are recommendation and record-keeping components. They do not execute experiments, access instruments, dispatch external actions, authenticate evidence sources, promote claims, or establish scientific truth.

**Implementation status:** first engine/test slice implemented on the W25–W27 feature branch; CI validation not yet run on the proposed PR head. The unchecked items above remain outstanding and the advanced-intelligence release remains HOLD until their acceptance evidence exists.




## Latest output progress — W26.8 and W26.9

~~~text
Output ID: W26.8
Title: Held-out active-learning evaluation harness
Implementation: MERGED — PR #694
Validation: CI WORKFLOWS SUCCESSFUL — 8 of 8 workflow runs completed successfully on exact tested head 74cb6a258a1f36c30aac26e0b616a58ecc484910; merge commit 6a3777a48eb5456b0465a51e9b520da64160dc18.
Evidence: src/imia/w26_8_evaluation.py; tests/test_w26_8_evaluation.py; docs/W26_8_HELD_OUT_ACTIVE_LEARNING_EVALUATION.md; PR https://github.com/tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture/pull/694.
Results: Paired per-case active-learning/baseline realized information-gain comparisons, prediction error, domain strata, overlap guards and negative pointwise gain retention are implemented.
Limitations: No independently curated benchmark dataset or empirical superiority result. Outcomes, priors and likelihoods remain caller supplied; no authenticated execution or measurement validation.
Next action: Add uncertainty summaries for paired held-out deltas, then evaluate on independently curated and predeclared cases.
Owner: IMIA maintainers
Last updated: 2026-12-25
~~~

~~~text
Output ID: W26.9
Title: Paired held-out evaluation uncertainty summaries
Implementation: IN PROGRESS — deterministic paired-case percentile bootstrap and exact sign-test utility proposed in PR.
Validation: NOT RUN until PR CI completes.
Evidence: src/imia/w26_9_uncertainty.py; tests/test_w26_9_uncertainty.py; docs/W26_9_PAIRED_EVALUATION_UNCERTAINTY.md.
Results: Reports mean/median paired delta, case-level direction/ties, seeded bootstrap interval and exact two-sided sign-test p-value.
Limitations: Statistical assumptions are not authenticated; no multiplicity correction; no independent dataset or scientific-superiority claim.
Next action: Run exact-head CI and then predeclare an independent benchmark protocol.
Owner: IMIA maintainers
Last updated: 2026-12-25
~~~


## W26 status correction and continuation — 2026-12-25

This dated status block supersedes the earlier W26.8/W26.9 progress notes above where they still say "pending" or "in progress."

- [x] W26.8 Held-out active-learning evaluation harness — merged PR #694, merge commit 6a3777a48eb5456b0465a51e9b520da64160dc18; 8/8 workflows passed on exact tested head 74cb6a258a1f36c30aac26e0b616a58ecc484910.
- [x] W26.9 Paired held-out evaluation uncertainty summaries — merged PR #695, merge commit 4ae181a8de8eccc67ce9aaeec99f1eb03a8e54b3; 13/13 check runs passed on exact tested head 7688c9145e7da8aca873b117925c6e58f1fd732f.
- [ ] W26.10 Sequential budget-aware experiment policy portfolios — implementation proposed in PR branch feat/w26-10-sequential-experiment-portfolios; CI and review pending.

W26.10 builds conditional recommendation branches over modeled outcomes, with explicit budget, risk, minimum-information-gain, maximum-step and human-approval-token gates. Approval tokens are caller supplied and not authenticated. No experiment is executed and no budget is spent by the planner.

Remaining empirical gate: independently curate and preregister held-out cases, freeze baselines and analysis choices, then report paired outcomes, uncertainty, calibration, cost and risk. Passing software checks does not establish empirical superiority or scientific truth.

---

## 2026-12-25 implementation update — W26.10 and W26.11

This dated addendum supersedes earlier pending status statements for these increments.

### W26.10 — Sequential budget-aware experiment policy

- **Implementation:** MERGED — PR [#696](https://github.com/tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture/pull/696).
- **Exact tested head:** `e9ee1016cb3c93c18d3f0cd58bf0152b93090743`.
- **Merge commit:** `6847e4be184cfc894d4fb7fcef75ce1917b767f8`.
- **Validation:** 13/13 check runs and 8/8 workflow runs succeeded on the exact tested head.
- **Limitations:** The planner produces modeled conditional recommendations; it does not execute experiments, authenticate approval tokens, validate measurements, or establish scientific truth.

### W26.11 — Frozen benchmark release provenance and integrity

- **Implementation:** IN PROGRESS — PR preparation branch `feat/w26-11-benchmark-release-provenance`.
- **Files:** `src/imia/w26_11_benchmark_release.py`, `tests/test_w26_11_benchmark_release.py`, and `docs/W26_11_BENCHMARK_RELEASE_PROVENANCE.md`.
- **Capability:** A canonical manifest binds train, validation, held-out test, split, source register, preregistration, candidate, baseline, analysis-plan, and environment artifacts to exact byte counts and SHA-256 digests. Verification rejects missing, extra, or modified artifact bytes.
- **Validation:** CI pending; no test result claimed before exact-head checks complete.
- **Limitations:** Hashes establish byte identity, not source authenticity, independent curation, split disjointness, representativeness, preregistration timing, or scientific validity. Existing signed source custody, split validation, and one-time held-out evaluation controls remain required.
- **Next gate:** Pass exact-head CI, then assemble and independently review a real benchmark release using permitted, independently sourced data. Synthetic fixtures are test fixtures only, not empirical evidence.



---

## 2026-12-25 implementation update — W26.11 merged and W26.12 submitted

### W26.11 — Frozen benchmark release provenance and integrity
- **Implementation:** MERGED — PR [#697](https://github.com/tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture/pull/697).
- **Exact tested head:** `e3fbe68216b8f070b909c88a5779584b03ac9cec`.
- **Merge commit:** `9daa9914eef2f8a4fd984a8dceddb52d5b7bb93b`.
- **Validation:** 13/13 check runs and 8/8 workflow runs succeeded on the exact tested head.
- **Limitations:** Byte integrity does not authenticate sources, prove independent curation, establish split disjointness or demonstrate scientific validity.

### W26.12 — Release-bound empirical evaluation
- **Implementation:** IN PROGRESS — branch `feat/w26-12-release-bound-policy-evaluation`.
- **Files:** `src/imia/w26_12_release_evaluation.py`, `tests/test_w26_12_release_evaluation.py`, and `docs/W26_12_RELEASE_BOUND_EVALUATION.md`.
- **Capability:** Verify the complete W26.11 artifact envelope before parsing; bind W26.8 held-out active-learning evaluation and W26.9 paired uncertainty to the exact manifest digest; preserve role digests and a canonical evaluation-result digest; reject malformed JSON, duplicate keys, missing/tampered bytes and train/validation overlap.
- **Validation:** Not yet run on a PR head. Unit tests are proposed; no CI or empirical result claimed.
- **Limitations:** The declared candidate bundle selects the installed W26.8 evaluator; arbitrary candidate code is not executed. The evaluator does not authenticate source provenance, prove preregistration timing, enforce held-out access controls or establish empirical superiority. Fixture tests are not independent benchmark observations.
- **Next gate:** Run exact-head CI, repair failures, then assemble and independently review a real benchmark release before interpreting comparative results.


---

## 2026-12-25 implementation update — W26.12 merged; W26.13 submitted

### W26.12 — Release-bound empirical evaluation
- **Implementation:** MERGED — PR #698; merge commit `ec8cadaec331a27103506ffca5cafab7e83d8d9a`.
- **Exact tested head:** `0e2e3725545e1487527f7d427cacb6df3559e7a1`.
- **Validation:** 13/13 check runs and 8/8 workflow runs succeeded on that exact head.
- **Limitations:** No independently curated benchmark data or empirical superiority result is established.

### W26.13 — Independent benchmark review and reproduction evidence
- **Implementation:** IN PROGRESS — branch `feat/w26-13-independent-benchmark-reproduction`.
- **Files:** `src/imia/w26_13_independent_benchmark_review.py`, `tests/test_w26_13_independent_benchmark_review.py`, and `docs/W26_13_INDEPENDENT_BENCHMARK_REVIEW.md`.
- **Capability:** Release-bound review attestations covering source/licensing, split/leakage, preregistration, candidate/baseline fairness, analysis plan and artifact completeness; two-reviewer declaration checks; reproduction receipts bound to release, evaluation and environment-lock digests; explicit exact-reproduction, discrepancy and blocked outcomes.
- **Validation:** NOT RUN until PR CI completes.
- **Limitations:** Reviewer identities, affiliations, independence, conflict declarations, actual review work, execution and environment provisioning are not authenticated. Distinct IDs/affiliations are declarations only. No independent benchmark release or reproduction is claimed.
- **Next gate:** Pass exact-head CI, then obtain real external review and a separately provisioned reproduction using independently sourced data and retained outputs.


---

## 2026-12-25 implementation update — W26.13 merged; W26.14 submitted

### W26.13 — Independent benchmark review and reproduction evidence
- **Implementation:** MERGED — PR #699; merge commit `ccfb785b2d50c08e4599ddd59364f7faee7117d0`.
- **Exact tested head:** `4e6dc9b6767e5aaf80c84b1c154628da9cef0e5f`.
- **Validation:** 13/13 check runs and 8/8 workflow runs passed on that exact head.
- **Limitations:** Attestations do not authenticate identity, reviewer independence, conflict declarations, actual review work or execution. No external review or independent reproduction is claimed.

### W26.14 — Content-verifiable evaluation and reproduction packages
- **Implementation:** IN PROGRESS — branch `feat/w26-14-reproduction-package-integrity`.
- **Files:** `src/imia/w26_14_reproduction_package.py`, `tests/test_w26_14_reproduction_package.py`, and `docs/W26_14_REPRODUCTION_PACKAGE_INTEGRITY.md`.
- **Capability:** Recompute W26.12 evaluation-report digest; verify exact W26.11 release, manifest and per-role artifact bindings; create a reproducibility package recording argument-vector command, working directory, Python/platform declaration and environment-lock digest; require report/package verification before issuing a W26.13 receipt.
- **Validation:** Pending exact-head CI.
- **Limitations:** Package creation does not execute commands or provision an isolated environment. Machine identity, actual execution, retained outputs and external reviewer independence remain unauthenticated.
- **Next gate:** Pass exact-head CI, then use a separately provisioned environment to run a real independently reviewed benchmark release and preserve raw outputs.


---

## 2026-12-25 implementation update — W26.14 merged; W26.15 submitted

### W26.14 — Content-verifiable evaluation and reproduction packages
- **Implementation:** MERGED — PR #700; merge commit `a65f6e6e8e87d7aee832237b94ed5c958a359440`.
- **Exact tested head:** `3efe748be8b60e817683df27cdae6cb12b4a730c`.
- **Validation:** 13/13 check runs and 8/8 workflow runs passed on that exact head.
- **Capability:** Recomputes W26.12 report digest, checks W26.11 release/artifact bindings, creates a digest-bound rerun package and gates W26.13 receipt creation on report/package verification.
- **Limitations:** The package does not execute commands or provision an environment; execution, machine identity and external reviewer independence remain unauthenticated.

### W26.15 — Content-addressed reproduction execution evidence
- **Implementation:** IN PROGRESS — branch `feat/w26-15-execution-evidence-bundle`.
- **Files:** `src/imia/w26_15_execution_evidence.py`, `tests/test_w26_15_execution_evidence.py`, and `docs/W26_15_EXECUTION_EVIDENCE.md`.
- **Capability:** Binds caller-captured exit status, timestamps, stdout/stderr and named raw output artifact digests to the W26.14 package; preserves failed runs; distinguishes exact digest match, discrepancy, process failure and completed-but-unassessed outcomes.
- **Validation:** Pending exact-head CI.
- **Limitations:** This is an evidence-record contract, not an execution runner. It does not sandbox or launch processes, provision environments, authenticate machine/person identity or timestamps, or establish independent reproduction or scientific truth. Raw payload bytes must be retained separately and supplied to the verifier.
- **Next gate:** Pass exact-head CI; then integrate with an independently managed runner and retain a real external reproduction bundle.


---

## 2026-12-25 implementation update — W26.15 merged; W26.16 submitted

### W26.15 — Content-addressed reproduction execution evidence
- **Implementation:** MERGED — PR #701; merge commit `4fa84f3f1df6f87d8d81c0714702bcedb45b0892`.
- **Exact tested head:** `d9b20102d82331e7f05b4a856ebfd878d6d6e042`.
- **Validation:** 13/13 check runs and 8/8 workflow runs passed on that exact head.
- **Capability:** Binds caller-captured exit status, timestamps, stdout/stderr and output-artifact byte digests to a W26.14 package; retains process failures and verifies retained payload bytes.
- **Limitations:** Evidence is caller-captured and content-addressed, not an authenticated execution or machine attestation.

### W26.16 — Opt-in controlled local reproduction runner
- **Implementation:** IN PROGRESS — branch `feat/w26-16-controlled-reproduction-runner`.
- **Files:** `src/imia/w26_16_reproduction_runner.py`, `tests/test_w26_16_reproduction_runner.py`, and `docs/W26_16_CONTROLLED_REPRODUCTION_RUNNER.md`.
- **Capability:** Verifies W26.14 package before invoking an explicitly allowlisted absolute executable with argv/no shell; enforces workspace-root path boundaries for cwd/output artifacts; captures output bytes and timeout/failure evidence through W26.15.
- **Validation:** Pending exact-head CI.
- **Limitations:** This is not a sandbox or trusted execution environment. It does not isolate OS resources, authenticate host/operator/timestamps, provision dependencies or independently validate scientific results. The current runner records completion as unassessed unless a separately validated result digest is supplied.
- **Next gate:** Pass exact-head CI; run only in a disposable, separately provisioned least-privilege environment and retain raw outputs plus independent review evidence.


---

## 2026-12-25 implementation update — W26.16 merged; W26.17 submitted

### W26.16 — Opt-in controlled local reproduction runner
- **Implementation:** MERGED — PR #702; merge commit 5ed0e3cdcd5c96e30e15e1186e62dae715ecabc4.
- **Exact tested head:** cf0952a412f9b9abeddd86c44c32077ed08f8cbe.
- **Validation:** 13/13 check runs and 8/8 workflow runs passed on that exact head.
- **Capability:** Verifies the reproduction package, runs an allowlisted argv without a shell, constrains working/output paths, and captures execution outputs and process-failure evidence.
- **Limitations:** A controlled local runner is not an OS-level sandbox, trusted execution environment or independent reproduction.

### W26.17 — Content-addressed reproduction environment snapshots
- **Implementation:** IN PROGRESS — branch feat/w26-17-reproduction-environment-snapshot.
- **Files:** src/imia/w26_17_environment_snapshot.py, tests/test_w26_17_environment_snapshot.py, and docs/W26_17_ENVIRONMENT_SNAPSHOT.md.
- **Capability:** Captures process-observed Python/runtime and platform fields, the resolved executable byte digest, and exact dependency-lock artifact digests; verification re-captures and compares the current environment.
- **Validation:** Pending exact-head CI.
- **Limitations:** A matching snapshot does not prove that lock files were installed, authenticate the host or operator, provide a trusted timestamp, or establish isolation. No independent external reproduction is claimed.
- **Next gate:** Pass exact-head CI, then execute a real preregistered reproduction in an independently administered disposable least-privilege environment and retain raw inputs, outputs and reviewer-verifiable records.


---

## 2026-12-25 implementation update — W26.17 merged; W27.1 submitted

### W26.17 — Content-addressed reproduction environment snapshots
- **Implementation:** MERGED — PR #703; merge commit \`a11c7c586790bfce7c0856082887aaa03fabc3a0\`.
- **Exact tested head:** \`15ae3b38a0b65ff2c149fa3676c6770d9a45c445\`.
- **Validation:** 13/13 check runs and 8/8 workflow runs passed on that exact head.
- **Capability:** Captures process-observed runtime metadata, executable bytes and dependency-lock artifact digests; verifies exact snapshot consistency.
- **Limitations:** Content hashes do not authenticate a host, prove dependency installation, establish isolation or provide a trusted timestamp.

### W27.1 — Signed reproduction provenance attestations
- **Implementation:** IN PROGRESS — branch \`feat/w27-1-signed-reproduction-attestation\`.
- **Files:** \`src/imia/w27_1_signed_attestation.py\`, \`tests/test_w27_1_signed_attestation.py\`, and \`docs/W27_1_SIGNED_REPRODUCTION_ATTESTATION.md\`.
- **Capability:** Adds optional Ed25519 signatures binding W26.17 environment snapshots and W26.15 execution evidence to a key fingerprint; verification checks exact record digests and an optional expected key identifier.
- **Validation:** Pending exact-head CI.
- **Limitations:** A signature proves possession/use of a private key, not the identity or role of its owner. Trusted key distribution, revocation, hardware-backed custody, timestamps, host identity, environment isolation and scientific truth remain external or unestablished.
- **Next gate:** Pass exact-head CI; then establish an independently governed key registry and execute a real reproduction in an independently administered environment.


---

## 2026-12-25 implementation update — W27.1 merged; W27.2 submitted

### W27.1 — Signed reproduction provenance attestations
- **Implementation:** MERGED — PR #704; merge commit `df2853c12cdf09f938666d13bde79194b0160067`.
- **Exact tested head:** `a4f079f153f4e4db9fe5c0ad52a285dc628c2a63`.
- **Validation:** 13/13 check runs and 8/8 workflow runs succeeded on that exact head.
- **Capability:** Ed25519 signature envelope binds W26.17 environment snapshot and W26.15 execution evidence digests to a signing key.
- **Limitations:** Signature validity does not establish key-owner identity, trusted time, host identity, independent reproduction or scientific truth.

### W27.2 — Governed reproduction-key trust policy
- **Implementation:** IN PROGRESS — branch `feat/w27-2-governed-key-trust-policy`.
- **Files:** `src/imia/w27_2_key_trust_policy.py`, `tests/test_w27_2_key_trust_policy.py`, and `docs/W27_2_KEY_TRUST_POLICY.md`.
- **Capability:** Resolves exactly one Ed25519 registry entry; enforces key scope, timezone-aware validity interval and revocation at an explicit verification time; delegates cryptographic and record-binding checks to W27.1.
- **Validation:** NOT RUN on a PR head; exact-head CI is pending.
- **Limitations:** The trust policy itself is caller-supplied and unauthenticated by this module. Verification time is explicit but not trusted. Key-owner identity, policy publisher identity, hardware custody, host attestation and scientific truth remain unestablished.
- **Next gate:** Pass exact-head CI; then add independently authenticated policy distribution and auditable key-rotation/revocation history.


---

## 2026-12-25 implementation update — W27.1 and W27.2 merged; W27.3 submitted

### W27.1 — Signed reproduction provenance attestations
- **Implementation:** MERGED — PR #704; merge commit `df2853c12cdf09f938666d13bde79194b0160067`.
- **Validation:** 13/13 check runs and 8/8 workflows passed on exact tested head `a4f079f153f4e4db9fe5c0ad52a285dc628c2a63`.
- **Limitations:** Signature validity does not authenticate key-owner identity, trusted time, host identity, independent reproduction or scientific truth.

### W27.2 — Governed reproduction-key trust policy
- **Implementation:** MERGED — PR #705; exact merged head `98858df451e4a4e7dc2291d2682dd3c2cd99ec63`.
- **Validation:** 13/13 check runs and 8/8 workflows passed on that exact head.
- **Capability:** Enforces unique key resolution, Ed25519 algorithm, scope, timezone-aware validity and revocation before delegating signature/evidence verification to W27.1.
- **Limitations:** The registry and verification time are caller-supplied; policy publisher and key-owner identity are not authenticated.

### W27.3 — Signed trust-policy snapshots and auditable revocation history
- **Implementation:** IN PROGRESS — branch `feat/w27-3-signed-trust-policy-history`.
- **Files:** `src/imia/w27_3_signed_policy_history.py`, `tests/test_w27_3_signed_policy_history.py`, and `docs/W27_3_SIGNED_POLICY_HISTORY.md`.
- **Capability:** Root-signed canonical snapshots bind W27.2 policies to sequence numbers, validity windows and predecessor digests. History verification checks signatures, sequence continuity, hash links, key retention, immutable key material and monotonic revocation.
- **Validation:** Pending exact-head CI.
- **Limitations:** Root trust provisioning, root-owner identity, trusted time, transparency gossip and durable anti-rollback state remain external. A caller must persist and pin the latest accepted sequence/digest. No host identity, independent reproduction or scientific truth is established.
- **Next gate:** Pass exact-head CI; then add durable pinned-head storage and independent root-governance/recovery procedures.


---

## 2026-12-25 implementation update — W27.3 merged; W27.4 submitted

### W27.3 — Signed trust-policy snapshots and revocation history
- **Implementation:** MERGED — PR #706; exact tested head `5d98990a3da676311a2e770f655318e970744f5b`.
- **Validation:** 13/13 check runs and 8/8 workflow runs passed; PR closed and merged.
- **Capability:** Root-signed policy snapshots bind canonical W27.2 policy bytes to validity windows, sequence numbers and predecessor digests; history checks key retention and monotonic revocation.
- **Limitations:** Root trust provisioning, trusted time and durable anti-rollback state remain external.

### W27.4 — Durable trust-state and anti-rollback enforcement
- **Implementation:** IN PROGRESS — branch `feat/w27-4-durable-trust-state-anti-rollback`.
- **Files:** `src/imia/w27_4_durable_trust_state.py`, `tests/test_w27_4_durable_trust_state.py`, and `docs/W27_4_DURABLE_TRUST_STATE.md`.
- **Capability:** Transactional SQLite trust-head persistence, root-key namespacing, exact-next-sequence and predecessor checks, plus comparison against an independently retained sequence/digest pin.
- **Validation:** Pending exact-head CI.
- **Limitations:** SQLite is not intrinsically rollback-proof. The independent pin must be stored outside the database in a separately protected system; this increment does not implement that external anchor.
- **Next gate:** Pass exact-head CI; then implement an independently administered append-only anchor adapter and recovery/reconciliation protocol.


---

## 2026-12-25 implementation update — W27.4 merged; W27.5 submitted

### W27.4 — Durable trust-state and anti-rollback enforcement
- **Implementation:** MERGED — PR #707; merge commit `6487ad65114b2d2df1a72f550ecd1e77dc00ea2f`.
- **Validation:** 13/13 check runs and 8/8 workflow runs passed on exact tested head `e549f2d91a2cc31be6e3e8ebc204b2afde1be6e6`.
- **Capability:** Transactional local trust-head persistence and comparison against an independently retained pin.
- **Limitations:** Local SQLite is not intrinsically rollback-proof.

### W27.5 — Independent append-only trust-anchor reference adapter
- **Implementation:** IMPLEMENTED — PR pending; branch `feat/w27-5-independent-trust-anchor`.
- **Files:** `src/imia/w27_5_trust_anchor.py`, `tests/test_w27_5_trust_anchor.py`, and `docs/W27_5_TRUST_ANCHOR.md`.
- **Capability:** Ed25519-authorized exact-head CAS requests, serialized append-only event recording, idempotent request retries, signed receipts, receipt-to-W27.4 pin conversion, and event-history verification.
- **Validation:** Pending exact-head CI.
- **Limitations:** SQLite is a reference backend. A truly independent anchor requires separate administration, key custody, backups and deployment; administrator tampering, trusted time, identity authentication, distributed consensus and scientific truth are not established.
- **Next gate:** Pass exact-head CI; deploy and independently operate the anchor service, then conduct crash/recovery and rollback drills.


---

## 2026-12-25 implementation update — W27.5 merged; W27.6 submitted

### W27.5 — Independent append-only trust-anchor reference adapter
- **Implementation:** MERGED — PR #708; merge commit `43af723c7882fb7e773bfa68c5b22bfc2ec5ad62`.
- **Validation:** 13/13 check runs and 8/8 workflow runs passed on exact tested head `b6cda6eed6837c689ddfee0861a0f288439a6412`.
- **Capability:** Signed update requests, exact-head CAS, append-only event log, idempotent retries, signed receipts, and receipt-to-pin conversion.
- **Limitations:** SQLite backend is a reference service; independent administration remains a deployment requirement.

### W27.6 — Remote authenticated trust-anchor API and recovery reconciliation
- **Implementation:** IMPLEMENTED — PR pending; branch `feat/w27-6-remote-anchor-recovery`.
- **Files:** `src/imia/w27_6_remote_anchor.py`, `tests/test_w27_6_remote_anchor.py`, `docs/W27_6_REMOTE_ANCHOR_RECOVERY.md`.
- **Capability:** JSON WSGI head/CAS API, HTTPS-only client with default certificate verification and redirect rejection, signed head/receipt verification, request-size bounds, and non-mutating local/remote reconciliation classifier.
- **Validation:** Pending exact-head CI.
- **Limitations:** TLS termination, service-key provisioning/rotation, human identity, remote backups, and operational crash drills remain external.
- **Next gate:** Pass exact-head CI, deploy behind independently administered TLS termination, and complete crash/recovery acceptance drills.


---

## 2026-12-25 implementation update — W27.6 remote receipt-binding hardening submitted

### W27.6.1 — Exact remote CAS receipt binding
- **Implementation:** IN REVIEW — PR pending; branch `fix/w27-6-remote-receipt-binding`.
- **Files:** `src/imia/w27_6_remote_anchor.py`, `tests/test_w27_6_remote_anchor.py`, and `docs/W27_6_REMOTE_ANCHOR_RECOVERY.md`.
- **Capability:** Validate root fingerprints before URL construction; verify every signed receipt field against the submitted compare-and-swap request; recompute and compare the canonical request-payload SHA-256; adversarial tests reject validly signed but mismatched receipts.
- **Validation:** Pending exact-head CI.
- **Limitations:** This binds a receipt to request bytes but does not authenticate the service operator, provide trusted time, establish independent deployment or prove scientific truth.
- **Next gate:** Pass exact-head CI before merge; then proceed to W27.7 independently retained receipts, recovery evidence and adversarial rollback/replay drills.


---

## 2026-12-25 implementation update — W27.8 recovery drills submitted

### W27.8 — Recovery drills and rollback detection
- **Implementation:** IN REVIEW — branch feat/w27-8-recovery-drills-rollback-detection.
- **Files:** src/imia/w27_8_recovery_drills.py, tests/test_w27_8_recovery_drills.py, docs/W27_8_RECOVERY_DRILLS.md.
- **Capability:** Deterministic crash-boundary scenarios, duplicate request-ID replay detection, rollback classification against a supplied monotonic high-water mark, local/archive sequence-and-snapshot digest consistency, digest-bound operator disposition, and non-mutating report verification.
- **Validation:** Initial CI exposed two check-semantics defects (valid restore at the high-water mark and treating absence of replay as a failed check); corrected with snapshot-pair validation and expanded regression coverage; exact-head rerun pending.
- **Limitations:** Simulated crash boundaries are not actual process/host/database crash injection. A caller-supplied high-water mark is not tamper-resistant; disposition records do not authenticate operator identity; no restore or trust-state mutation is performed.
- **Next gate:** Pass exact-head CI, then execute an independently witnessed recovery rehearsal using separately administered retention and a tamper-resistant monotonic state source.

## 2026-12-25 implementation update — W27.7 receipt archive submitted

### W27.7 — Independently retainable trust-anchor receipt archives and recovery comparison
- **Implementation:** IN REVIEW — PR pending; branch `feat/w27-7-independent-receipt-archive-recovery`.
- **Files:** `src/imia/w27_7_receipt_archive.py`, `tests/test_w27_7_receipt_archive.py`, `docs/W27_7_RECEIPT_ARCHIVE_RECOVERY.md`.
- **Capability:** Canonical portable archive of a complete Ed25519-signed receipt chain; validates root, service key, request IDs, sequence transitions, predecessor snapshot and receipt digests; bounded JSON import rejects duplicate keys; exclusive create refuses overwrite; non-mutating local/archive recovery classifier.
- **Validation:** Pending exact-head CI.
- **Limitations:** A file written successfully is not proof of independent administration, immutable retention, trusted time, or disaster-recovery readiness. External retention and witnessed restore drills remain deployment requirements.
- **Next gate:** Exact-head CI; then a controlled external-retention and recovery drill.


---

## 2026-12-25 implementation update — W27.9 merged; W27.10 submitted

### W27.9 — Witnessed recovery-rehearsal evidence
- **Implementation:** MERGED — PR #713; merge commit 8dd4fc7cfd1d203fd99a99c804e94515b4b2b27a.
- **Exact tested head:** d6cf4ef56a719034e0346dbc1dee05899be88ff3.
- **Validation:** 13/13 check runs and 8/8 workflow runs passed.
- **Capability:** Digest-bound W27.8 report, external-retention and monotonic evidence schemas, and retained Ed25519 witness attestations.
- **Limitations:** Caller-supplied keys, timestamps and domain labels do not independently authenticate identities, trusted time, retention-provider state or real-world rehearsal execution.

### W27.10 — Governed witness-key registry and revocation
- **Implementation:** IN REVIEW — branch feat/w27-10-governed-witness-key-registry.
- **Files:** src/imia/w27_10_witness_key_registry.py, tests/test_w27_10_witness_key_registry.py, docs/W27_10_WITNESS_KEY_REGISTRY.md.
- **Capability:** Authority-signed generation-numbered registry, key fingerprints, role/domain binding, activation windows, effective revocation, and minimum-generation anti-rollback verification.
- **Validation:** Pending exact-head CI.
- **Limitations:** Authority identity, trusted time, independent key custody and registry generation storage remain external governance requirements.
- **Next gate:** Exact-head CI, then independent key custody and revocation-publication integration.

## 2026-12-25 implementation update — W27.8 merged; W27.9 submitted

### W27.8 — Recovery drills and rollback detection
- **Implementation:** MERGED — PR #712; merge commit `e86b1fa52a10e8f4395ed99d508d501476c8bab6`.
- **Exact tested head:** `74b518a51bb03553b9dbda524e8ed8b89919ea82`.
- **Validation:** 8/8 workflow runs passed on the exact tested head.
- **Capability:** Deterministic crash-boundary recovery scenarios, replay indicators, high-water rollback classification, snapshot-digest divergence detection, and report-bound operator disposition.
- **Limitations:** Modeled crash boundaries are not live crash injection; high-water input is caller-supplied; disposition does not authenticate identity or execute restore.

### W27.9 — Witnessed recovery-rehearsal evidence
- **Implementation:** SUBMITTED — branch `feat/w27-9-witnessed-recovery-evidence`.
- **Files:** `src/imia/w27_9_witnessed_recovery_evidence.py`, `tests/test_w27_9_witnessed_recovery_evidence.py`, and `docs/W27_9_WITNESSED_RECOVERY_EVIDENCE.md`.
- **Capability:** Digest-binds a passed W27.8 report to external-retention evidence and monotonic high-water evidence; retains and re-verifies Ed25519 attestations from a distinct-domain witness quorum; detects evidence-bundle tampering and signature replay.
- **Validation:** Pending pull-request exact-head CI.
- **Limitations:** Keys, evidence references, timestamps, and administration-domain labels are caller-supplied. Signature verification does not authenticate witness identity, cloud-provider retention, source administration, trusted time, or actual rehearsal execution. No state is mutated.
- **Next gate:** Pass exact-head CI; then verify provider retention and monotonic-source records out of band during an independently administered, witnessed recovery rehearsal.


## Latest output progress — W27.11 witness-registry transparency checkpoints

**Output ID:** W27.11  
**Title:** Hash-linked witness-registry checkpoint history and anti-rollback verification  
**Implementation:** IMPLEMENTED IN PR; review and CI pending  
**Validation:** NOT YET RUN on the submitted head  
**Evidence:** `src/imia/w27_11_witness_registry_checkpoints.py`, `tests/test_w27_11_witness_registry_checkpoints.py`, `docs/W27_11_WITNESS_REGISTRY_CHECKPOINTS.md`.  
**Capability:** Each signed checkpoint binds one registry generation to its digest and the preceding checkpoint digest. Verification requires a complete ordered genesis-to-head sequence, contiguous generations, valid authority signatures, and exact registry/head agreement before evidence verification. Tests cover omission, reordering, duplication/replay, forked links, tampering, wrong authority, stale minimum generation, and registry substitution.  
**Limitations:** The supplied chain is not a public transparency log. A self-consistent older chain cannot reveal a newer chain unless the verifier retains a trusted minimum generation or checkpoint digest. Trusted time, real-world authority identity, external publication, independent witnesses, and operational key custody remain unestablished.  
**Next action:** Run exact-head CI, repair any failures, and require all checks to pass before merge.


## 2026-12-25 implementation update — W27.12 witnessed Merkle transparency log

### W27.12 — Portable Merkle inclusion proofs and witnessed tree-head comparison
- **Implementation:** IN REVIEW — PR pending; branch `feat/w27-12-witnessed-transparency-log`.
- **Files:** `src/imia/w27_12_witnessed_transparency_log.py`, `tests/test_w27_12_witnessed_transparency_log.py`, and `docs/W27_12_WITNESSED_TRANSPARENCY_LOG.md`.
- **Capability:** Canonical, domain-separated Merkle leaves and nodes; inclusion-proof generation and verification for arbitrary tree sizes; Ed25519-signed tree heads; pinned previous-head continuity; minimum-size rollback rejection; and same-size split-view detection across observer-supplied heads.
- **Limitations:** No hosted publication, external gossip transport, trusted time, authenticated observer identities, durable pin storage, or Merkle consistency proof between arbitrary tree sizes. A valid proof establishes inclusion only relative to the supplied signed root.
- **Next gate:** Exact-head CI, then independent publication/gossip adapters and RFC-6962-style consistency proofs.


## 2026-12-25 implementation update — W27.13 Merkle append-only consistency proofs

### W27.13 — Compact consistency proofs between witnessed tree heads
- **Implementation:** IN REVIEW — branch `feat/w27-13-merkle-consistency-proofs`.
- **Files:** `src/imia/w27_13_merkle_consistency.py`, `tests/test_w27_13_merkle_consistency.py`, and `docs/W27_13_MERKLE_CONSISTENCY_PROOFS.md`.
- **Capability:** Generate and verify RFC-6962-style audit paths proving that an older non-empty Merkle tree is an exact prefix of a newer tree, without transferring all leaves; reject rollback, malformed paths, altered prefixes, and equal-size root disagreement.
- **Validation:** Exhaustive property-style tests cover every old/new size pair through 39 leaves, plus adversarial corruption and rollback cases. Exact-head CI pending.
- **Limitations:** Consistency is relative to supplied roots and the W27.12 hash construction. It does not prove event completeness, trusted time, observer identity, durable pinning, or prevent a signing authority from publishing conflicting histories.
- **Next gate:** Pass every required check on the exact latest PR head; then integrate proof verification with signed tree-head acceptance and durable external pinning/gossip adapters.


## 2026-12-25 implementation update — W27.14 pinned signed tree-head extension

### W27.14 — Integrated signed-head and Merkle consistency acceptance
- **Implementation:** IN REVIEW — branch `feat/w27-14-pinned-tree-head-extension`.
- **Files:** `src/imia/w27_14_pinned_tree_head_extension.py`, `tests/test_w27_14_pinned_tree_head_extension.py`, and `docs/W27_14_PINNED_TREE_HEAD_EXTENSION.md`.
- **Capability:** Compose W27.12 Ed25519 tree-head verification and W27.13 append-only consistency proofs; enforce expected log ID, exact durable prior-head pin, authority-key pin, direct previous-head linkage, minimum tree size, and strict tree growth.
- **State handling:** Verification is non-mutating and returns the accepted digest/size with an explicit pin-update requirement. Durable atomic pin advancement remains the caller's responsibility.
- **Validation:** Adversarial tests cover valid extension, wrong pin/log/authority, tampering, corrupt proof, rollback floor, and broken previous-head linkage. Exact-head CI pending.
- **Limitations:** Does not provide durable pin storage, public publication, gossip, trusted time, identity authentication, or event-completeness guarantees.
- **Next gate:** All required CI checks must pass on the exact latest PR head before merge.


---

## 2026-12-25 implementation update — W27.15 durable checkpoint pin store

### W27.15 — Transactional durable pins and compare-and-swap advancement
- **Implementation:** IN REVIEW — branch `feat/w27-15-durable-checkpoint-pin-store`.
- **Files:** `src/imia/w27_15_durable_checkpoint_pin_store.py`, `tests/test_w27_15_durable_checkpoint_pin_store.py`, and `docs/W27_15_DURABLE_CHECKPOINT_PIN_STORE.md`.
- **Capability:** Namespaced SQLite pin records bind log ID, pinned Ed25519 authority fingerprint, signed tree-head digest, tree size and root. Insert-only initialization, W27.14 extension verification, transactional compare-and-swap advancement, replay/stale-writer rejection and external-pin reconciliation.
- **Validation:** Regression tests added for valid extension, initialization overwrite, stale digest, wrong log, replay, authority namespace separation, malformed input and database deletion.
- **Limitations:** SQLite transactions provide local atomicity, not intrinsic rollback resistance or hardware-backed immutability. The external monotonic pin requires separate administrative protection. Trusted time, authenticated operator identity, public gossip, event completeness and scientific truth remain unestablished.
- **Next gate:** Pass all required checks on the exact latest PR head; then conduct platform-specific crash/recovery and independently witnessed rollback drills.


---

## 2026-12-25 implementation update — W27.16 independent checkpoint anchor bridge

### W27.16 — Bind witnessed Merkle checkpoints to an independent signed anchor
- **Implementation:** IN REVIEW — branch `feat/w27-16-independent-checkpoint-anchor`.
- **Files:** `src/imia/w27_16_checkpoint_anchor.py`, `tests/test_w27_16_checkpoint_anchor.py`, and `docs/W27_16_CHECKPOINT_ANCHOR.md`.
- **Capability:** Canonical checkpoint-state digest binds log ID, authority-key fingerprint, signed tree-head digest, Merkle size and root. W27.14 verifies later checkpoint extensions; W27.5 signed CAS requests and receipts bind the checkpoint state to an independently operated anchor namespace.
- **Sequence semantics:** Anchor sequence counts checkpoint receipts, not Merkle leaves, so a publication may extend the tree by multiple leaves while advancing the anchor by exactly one receipt.
- **Validation:** Tests cover genesis, a multi-leaf extension, signed receipt binding, tampering, wrong-log and stale-pin rejection, and anchor history verification.
- **Limitations:** The W27.5 SQLite service remains a reference backend; independent administration, key custody, trusted time, public gossip, provider retention and out-of-band genesis authentication remain operational requirements.
- **Next gate:** Pass exact-head CI; then deploy the anchor in a separate administrative domain and conduct witnessed checkpoint recovery/reconciliation drills.


---

## 2026-12-25 implementation update — W27.17 witnessed checkpoint recovery

### W27.17 — Read-only checkpoint recovery and reconciliation assessment
- **Implementation:** IN REVIEW — branch `feat/w27-17-witnessed-checkpoint-recovery`.
- **Files:** `src/imia/w27_17_checkpoint_recovery.py`, `tests/test_w27_17_checkpoint_recovery.py`, and `docs/W27_17_CHECKPOINT_RECOVERY.md`.
- **Capability:** Verify a complete genesis-to-head W27.5 receipt sequence, anchor-domain binding, unique request IDs, contiguous sequence and checkpoint digest linkage; verify a candidate W27.16 signed checkpoint and require exact equality with the latest independently anchored checkpoint state.
- **Recovery behavior:** Report MATCHES_ANCHOR, MISSING, or CONFLICTS_WITH_ANCHOR. Missing state yields an operator-reviewed rebuild recommendation; conflicting state is quarantined for review. The module is read-only and never mutates local storage.
- **Validation:** Adversarial unit tests added for missing/matching/conflicting local pins, receipt tampering, skipped genesis, unanchored candidate substitution, wrong domain and replay. Exact-head CI pending.
- **Limitations:** Requires the complete receipt history and configured trust keys. It does not restore storage, authenticate key owners, establish trusted time or prove operational independence, event completeness, or scientific truth.
- **Next gate:** Pass all required checks on the exact latest PR head; then run an independently administered crash/rollback recovery rehearsal with externally retained receipts and documented operator actions.

---

## 2026-12-25 implementation update — W27.18 independent-key anchor quorum

### W27.18 — Multi-witness checkpoint corroboration
- **Implementation:** MERGED — PR #726; merge commit `900a074bbd0e4842fe46d53ce6329a6c02412ca6`.
- **Exact tested head:** `0e6c35644c12fbc8c68ee0c453ddcba797747910`.
- **Validation:** 13/13 check runs and 8/8 workflow runs passed on the exact merged head.
- **Capability:** Verify each complete witness receipt history through W27.17 and require a configurable threshold of distinct Ed25519 receipt-signing keys to attest the same checkpoint-state digest.
- **Limitations:** Distinct keys do not prove independent ownership, infrastructure, administration, custody, or availability. This module does not contact services or establish trusted time or scientific truth.
- **Next gate:** Add signed, reviewable operational evidence coverage for witness ownership, administration, hosting, key custody, and retention; preserve the distinction between signed assertions and verified real-world independence.

## 2026-12-25 implementation update — W27.19 operational-independence evidence

### W27.19 — Signed operational-independence evidence coverage
- **Implementation:** IN REVIEW — branch `feat/w27-19-operational-witness-independence-evidence`.
- **Files:** `src/imia/w27_19_operational_independence_evidence.py`, `tests/test_w27_19_operational_independence_evidence.py`, and `docs/W27_19_OPERATIONAL_INDEPENDENCE_EVIDENCE.md`.
- **Capability:** Verify Ed25519 signatures over canonical evidence-reference records binding each witness, claimed operational domain, evidence dimension, SHA-256 reference digest, reviewer ID, and reviewer domain. Require complete evidence-reference coverage for ownership, administration, hosting, key custody, and retention, plus a configurable count of distinct claimed operational domains.
- **Fail-closed behavior:** Missing dimensions, malformed digests, invalid signatures, duplicate witness IDs, and insufficient distinct claimed domains do not count toward readiness.
- **Validation:** Adversarial tests cover complete coverage, missing dimensions, payload substitution, duplicate IDs, same-domain insufficiency, malformed digests, threshold validation, and custom dimensions. Exact-head CI pending.
- **Limitations:** Signatures authenticate bytes under supplied keys only. The module does not retrieve or hash referenced artifacts, authenticate reviewer identities, verify organizational or infrastructure facts, prove real-world independence, establish trusted time, or establish scientific truth.
- **Next gate:** Pass exact-head CI; then perform out-of-band reviewer identity, provider, governance, and key-custody audits before any operational-independence claim.


## 2026-12-25 implementation update — W27.20 evidence artifact content verification

### W27.20 — Verify bytes behind signed evidence references
- **Implementation:** IN REVIEW — branch `feat/w27-20-evidence-artifact-content-verification`.
- **Files:** `src/imia/w27_20_evidence_artifact_verification.py`, tests, W27.20 design note, and the W27.19 accepted-attestation output extension.
- **Capability:** Require every W27.19-accepted signed evidence reference to resolve to caller-supplied bytes whose SHA-256 digest exactly matches the signed digest.
- **Fail-closed behavior:** Missing references, digest mismatches, malformed artifact maps, and invalid signed evidence prevent a successful content-verification result.
- **Validation:** Tests cover matching bytes, missing artifacts, tampering, invalid signatures, non-byte substitutes, and custom dimensions/thresholds. Exact-head CI pending.
- **Limitations:** The adapter does not fetch files, read paths, authenticate artifact sources or reviewers, establish evidentiary relevance, prove operational independence, or establish scientific truth. The caller controls acquisition and must govern it separately.
- **Next gate:** Pass exact-head CI; then design a separately reviewed allow-listed acquisition adapter with source provenance and resource limits.


## 2026-12-25 implementation update — W27.21 allow-listed evidence acquisition policy

### W27.21 — Deterministic policy gate for externally acquired evidence
- **Implementation:** IN REVIEW — branch `feat/w27-21-allowlisted-evidence-acquisition-policy`.
- **Files:** `src/imia/w27_21_evidence_acquisition_policy.py`, `tests/test_w27_21_evidence_acquisition_policy.py`, and `docs/W27_21_EVIDENCE_ACQUISITION_POLICY.md`.
- **Capability:** Validate caller-supplied acquisition receipts against exact HTTPS host allow-lists, redirect prohibition, HTTP status, declared TLS status, content-type allow-lists, byte-length and maximum-size limits, SHA-256 digest, and unique evidence references. Returns accepted bytes for subsequent W27.20 signed-reference verification.
- **Fail-closed behavior:** Rejects unapproved hosts, non-HTTPS URLs, credentials, fragments, nonstandard ports, redirects, non-200 responses, unapproved content types, missing/malformed fields, size/length/digest mismatches, and duplicate references.
- **Validation:** Adversarial unit tests cover each policy boundary. Exact-head CI pending.
- **Limitations:** This is not a downloader and performs no DNS, HTTP, TLS, filesystem, or URL access. TLS and acquisition timestamps are caller assertions, not independently verified facts. Source authenticity, trusted time, evidence relevance, organizational identity, operational independence, and scientific truth remain unestablished.
- **Next gate:** Pass exact-head CI; then implement a separately reviewed sandboxed downloader with DNS/IP rebinding defenses, redirect controls, response streaming limits, and auditable acquisition logs.


## 2026-12-25 implementation update — W27.22 governed evidence acquisition and verification pipeline

### W27.22 — Compose acquisition policy with signed-reference verification
- **Implementation:** IN REVIEW — branch `feat/w27-22-governed-evidence-acquisition-verification-pipeline`.
- **Files:** `src/imia/w27_22_governed_evidence_pipeline.py`, `tests/test_w27_22_governed_evidence_pipeline.py`, and `docs/W27_22_GOVERNED_EVIDENCE_PIPELINE.md`.
- **Capability:** Compose W27.21 receipt policy validation with W27.20 Ed25519-attestation and signed SHA-256 artifact verification. Require exact equality between acquired and signed evidence-reference sets; reject missing and unreferenced artifacts. Stop before signed verification if any acquisition record fails. Public result never returns artifact bytes.
- **Validation:** Adversarial tests cover successful composition, policy rejection, receipt-versus-signed digest disagreement, missing and extra references, and invalid signatures. Exact-head CI pending.
- **Limitations:** No downloader, DNS, network, TLS, filesystem, or URL access. TLS and timestamps remain caller assertions. Does not authenticate sources/reviewers/domains, establish trusted time or evidentiary relevance, or prove scientific truth.
- **Next gate:** Pass exact-head CI; then design a separately sandboxed acquisition adapter with DNS/IP rebinding defenses and independent transport evidence.


## 2026-12-25 implementation update — W27.23 DNS destination safety preflight

### W27.23 — SSRF-resistant DNS destination authorization
- **Implementation:** IN REVIEW — branch `feat/w27-23-dns-destination-safety-gate`.
- **Files:** `src/imia/w27_23_dns_destination_safety.py`, `tests/test_w27_23_dns_destination_safety.py`, and `docs/W27_23_DNS_DESTINATION_SAFETY.md`.
- **Capability:** Validate caller-supplied DNS answer sets against exact HTTPS hostname allow-lists; reject any non-global/special-purpose address, mixed public/private answers, duplicates, malformed answers, excessive answer counts, credentials, fragments, and nonstandard ports. Return canonical pinned IP literals only for fully accepted answer sets.
- **Transport contract:** A downstream adapter must connect directly to an approved pinned IP without resolving again, while validating TLS SNI/certificate identity against the original hostname.
- **Validation:** Adversarial tests cover IPv4/IPv6 loopback, private, link-local, multicast, unspecified, mixed answer sets, duplicate/canonicalization, URL bypasses, malformed input, and answer-count limits. Exact-head CI pending.
- **Limitations:** No DNS lookup or network access occurs. Supplied DNS answers are not authenticated; the module cannot enforce downstream IP pinning. DNS rebinding/TOCTOU remains possible unless the transport honors the pin. No TLS, source identity, trusted time, evidence relevance, operational independence, or scientific truth is established.
- **Next gate:** Pass all required checks on the exact PR head; then implement a transport adapter that pins sockets to authorized addresses, validates TLS against the original host, disables redirects, and enforces streaming response limits.



## 2026-12-25 implementation update — W27.24 pinned HTTPS evidence transport

### W27.24 — Bounded acquisition over authorized pinned connections
- **Implementation:** IN PROGRESS — branch feat/w27-24-pinned-evidence-transport.
- **Files:** src/imia/w27_24_pinned_evidence_transport.py, tests/test_w27_24_pinned_evidence_transport.py, and docs/W27_24_PINNED_EVIDENCE_TRANSPORT.md.
- **Capability:** Use W27.23 to authorize caller-supplied DNS answers, connect directly to an authorized IP literal, preserve the original hostname for TLS SNI/certificate validation and HTTP Host, reject redirects, enforce status/content-type/Content-Length policies, stream under a byte limit, compute SHA-256, and reject the entire batch if any request fails. Metadata-only audit summaries exclude artifact bytes; acquisition records carry bytes for W27.22 signed-reference verification.
- **Validation:** Deterministic fake-connection tests cover pinned address selection, original-host binding, redirect rejection, streaming limits, content-type rejection, batch atomicity, private-address rejection and path/query preservation. Exact-head CI pending.
- **Limitations:** DNS answers remain caller-supplied and unauthenticated; local acquisition timestamps are untrusted. TLS hostname validation does not establish organizational identity, evidence relevance, operational independence or scientific truth. The adapter is not a sandbox; production needs OS/container egress controls and resource quotas.
- **Next gate:** Pass exact-head CI, inspect transport/security findings, then integrate acquisition records with W27.22 and add bounded aggregate-batch resource accounting.


## 2026-12-25 implementation update — W27.25 aggregate-bounded governed evidence acquisition

### W27.25 — Compose pinned transport with signed evidence verification under batch resource limits
- **Implementation:** IN REVIEW — branch `feat/w27-25-bounded-governed-acquisition`.
- **Files:** `src/imia/w27_25_bounded_governed_acquisition.py`, `tests/test_w27_25_bounded_governed_acquisition.py`, `docs/W27_25_BOUNDED_GOVERNED_ACQUISITION.md`, and aggregate-byte enforcement in W27.24 transport.
- **Capability:** Enforce request-count limits before network activity, per-artifact streaming limits and an aggregate batch byte budget during streaming. Compose successful W27.24 acquisition records directly with W27.22 signed-reference verification; no partial batch is verified. Public results expose verification metadata and metadata-only audit summaries, never artifact bytes.
- **Validation:** Added deterministic tests for preflight request-count rejection, aggregate-budget propagation, W27.22 composition, fail-closed transport rejection, and byte-free public output. Existing W27.24 tests exercise streaming and transport defenses. Exact-head CI pending.
- **Limitations:** DNS answers remain caller-supplied and unauthenticated; local timestamps are untrusted. TLS hostname validation is not organizational identity. This layer is not a process sandbox, trusted timestamp service, persistent artifact store, or proof of source/reviewer identity, operational independence, evidentiary relevance, or scientific truth.
- **Next gate:** Pass exact-head CI and inspect security/resource behavior; then add bounded retry policy and explicit per-host concurrency/rate controls without weakening pinning or batch atomicity.


## 2026-12-25 implementation update — W27.27 bounded retries and per-host request governance

### W27.27 — Retry transient pinned transport failures under per-host limits
- **Implementation:** IN REVIEW — branch `feat/w27-27-bounded-retry-host-limits`.
- **Files:** `src/imia/w27_27_retry_host_controls.py`, `tests/test_w27_27_retry_host_controls.py`, and `docs/W27_27_RETRY_HOST_CONTROLS.md`.
- **Capability:** Wrap W27.24 with bounded retries for idempotent GET connection timeout/reset/abort/broken-pipe failures and selected HTTP 429/5xx statuses. Retries retain the exact authorized IP pin and original hostname. A reusable per-host governor supplies an attempt budget, concurrency semaphore, and minimum interval between attempts.
- **Fail-closed behavior:** TLS errors, redirects, content/policy failures, and response-body streaming failures are not retried or failed over to alternate pins. W27.24 retains batch atomicity and artifact/aggregate byte limits.
- **Validation:** Deterministic tests cover transient retries, pin reuse, TLS/redirect non-retry, attempt exhaustion, shared per-host attempt budgets, and pre-network configuration rejection. Exact-head CI pending.
- **Limitations:** Per-host governance is process-local when the same governor instance is shared. No distributed limiter, cross-process guarantee, retry-after parsing, circuit breaker, authenticated DNS, trusted time, source identity, evidence relevance, or scientific truth is established.
- **Next gate:** Pass all required exact-head checks; then add cancellation/deadline propagation and observable retry telemetry without exposing artifact bytes.


## 2026-12-25 implementation update — W27.28 cancellation, deadlines, and retry telemetry

### W27.28 — Cooperative stop controls and metadata-only retry observability
- **Implementation:** IMPLEMENTED on branch `feat/w27-28-cancellation-deadline-telemetry`; PR validation pending.
- **Files:** `src/imia/w27_28_cancellation_deadline_telemetry.py`, `tests/test_w27_28_cancellation_deadline_telemetry.py`, `docs/W27_28_CANCELLATION_DEADLINE_TELEMETRY.md`; W27.24 and W27.27 transport/retry layers now accept internal cancellation checkpoints.
- **Capability:** Adds caller cancellation callback and absolute monotonic deadline. Checks occur before artifacts/pins and attempts, between streamed chunks, and during bounded retry backoff. Telemetry reports per-host attempts, retryable HTTP/transport errors, elapsed/backoff time, and stop flags.
- **Fail-closed behavior:** Cancellation, deadline expiry, or cancellation-callback failure rejects the complete batch with no acquisition records or artifact audit rows. Existing pin reuse, TLS hostname validation, retry classification, host governance, and byte ceilings remain composed.
- **Validation:** Deterministic regression tests cover pre-network cancellation, deadline expiry, streaming cancellation, backoff cancellation, callback failure, atomic rejection, and telemetry redaction. Exact-head CI pending.
- **Limitations:** Cooperative checks cannot interrupt a blocked socket connect/read or semaphore wait. Finite socket timeouts remain necessary; hard I/O interruption requires transport-level cancellation. Deadline is monotonic/process-local, not trusted time. Host governance remains process-local. No source authenticity, evidence relevance, operational independence, or scientific truth is established.
- **Next gate:** Pass exact-head CI; review cancellation behavior under blocking I/O and ensure telemetry remains metadata-only.

## 2026-12-25 implementation update — W27.29 cancellable host-governance waits

### W27.29 — Cooperative cancellation while queued for per-host capacity
- **Implementation:** IMPLEMENTED on branch `feat/w27-29-cancellable-host-governance-waits`; PR validation pending.
- **Files:** `src/imia/w27_27_retry_host_controls.py`, `tests/test_w27_29_cancellable_host_governance_waits.py`, and `docs/W27_29_CANCELLABLE_HOST_GOVERNANCE_WAITS.md`; W27.28 resource-limit documentation clarified.
- **Capability:** Per-host semaphore acquisition now uses timed polling with cancellation/deadline checkpoints. Minimum-interval rate waits poll in short slices and reuse the deadline-aware sleep callback. Cancellation or callback failure after semaphore acquisition releases the slot.
- **Fail-closed behavior:** An interrupted governance wait raises the existing acquisition-interruption signal; W27.24 rejects the complete batch and records no acquisition evidence. A cancelled rate-wait reservation consumes one host attempt-budget reservation but does not create a connection or increment observed network-attempt telemetry.
- **Validation:** Added deterministic tests for cancellation while queued, callback exception slot-release safety, cancellation during rate waits, and final-checkpoint cancellation. Exact-head CI pending.
- **Limitations:** Cooperative polling is not thread preemption and does not interrupt blocked socket connect/read or a blocking callback. Detection latency is bounded by the polling interval plus scheduler delay. Host governance remains process-local. No source authenticity, evidence relevance, operational independence, or scientific truth is established.
- **Next gate:** Pass exact-head CI; inspect concurrency/race behavior and verify no semaphore leaks or changes to retry/pinning/batch-atomicity semantics.

## 2026-12-25 implementation update — W27.30 bounded numeric Retry-After

### W27.30 — Respect bounded server retry hints without weakening cancellation
- **Implementation:** IMPLEMENTED on branch `feat/w27-30-bounded-retry-after`; PR validation pending.
- **Files:** `src/imia/w27_27_retry_host_controls.py`, expanded `tests/test_w27_27_retry_host_controls.py`, `docs/W27_30_BOUNDED_RETRY_AFTER.md`, and updated W27.27 retry policy documentation.
- **Capability:** Parses finite non-negative numeric Retry-After delta-seconds. Within the configured maximum backoff, the selected delay is the greater of the exponential delay and server hint. If a valid numeric hint exceeds the cap, the response is not retried early and is returned for W27.24 policy rejection. Malformed and HTTP-date values fall back to bounded exponential backoff.
- **Fail-closed behavior:** Remote headers cannot cause unbounded sleep. Existing retry attempt limits, exact authorized IP reuse, TLS hostname validation, redirect prohibition, content checks, byte limits, and batch atomicity remain intact. The existing W27.28 controlled sleeper preserves cancellation/deadline checkpoints.
- **Validation:** Added deterministic tests for in-cap numeric hints, over-cap no-early-retry behavior, and HTTP-date fallback. Exact-head CI pending.
- **Limitations:** HTTP-date Retry-After parsing is intentionally unsupported; the cap may result in rejection rather than retry. No source identity, evidence authenticity, relevance, operational independence, or scientific truth is established.
- **Next gate:** Pass exact-head CI and inspect the final retry path, especially response cleanup when an over-cap hint causes immediate policy rejection.


## 2026-12-25 implementation update — W27.31 per-host circuit breaker

### W27.31 — Stop repeated requests to transiently unhealthy hosts
- **Implementation:** IMPLEMENTED on branch `feat/w27-31-host-circuit-breaker`; exact-head validation pending.
- **Files:** `src/imia/w27_31_host_circuit_breaker.py`, `tests/test_w27_31_host_circuit_breaker.py`, and `docs/W27_31_HOST_CIRCUIT_BREAKER.md`.
- **Capability:** Adds a reusable, thread-safe CLOSED/OPEN/HALF_OPEN breaker keyed by normalized host. Consecutive retryable transport failures and HTTP 429/5xx responses open the circuit at a configurable threshold. After a monotonic cooldown, exactly one half-open probe is admitted; HTTP 200 closes/reset the breaker and retryable failure reopens it. Open circuits reject without network activity.
- **Composition:** Wraps W27.27 without changing W27.23 pin authorization, W27.24 transport policy, W27.28 cancellation controls, or W27.30 Retry-After behavior.
- **Limitations:** In-memory and process-local; not distributed or durable. Neutral outcomes such as TLS/policy failures release a probe without counting as availability failures. Circuit state is not source authentication, evidence relevance, or scientific truth.
- **Next gate:** Pass all exact-head checks; then test breaker behavior under concurrent callers and verify the no-network-open-state property with multi-pin destinations.


## 2026-12-25 implementation update — W27.32 concurrent circuit-breaker assurance

### W27.32 — Exercise half-open probe admission under real thread contention
- **Implementation:** IMPLEMENTED on branch `feat/w27-32-concurrent-circuit-breaker-assurance`; exact-head CI pending.
- **Files:** `tests/test_w27_32_concurrent_circuit_breaker.py` and `docs/W27_32_CONCURRENT_CIRCUIT_BREAKER_ASSURANCE.md`.
- **Capability under test:** 24 simultaneous threads contend for a single half-open probe; exactly one is admitted. Additional tests cover per-host isolation, exact cooldown-boundary admission, and concurrent snapshots during state transitions.
- **Scope:** No runtime behavior change; deterministic in-process tests only, with no live network.
- **Limitations:** Does not establish cross-process or distributed coordination, restart durability, real-network concurrency, source identity, evidence relevance, operational independence, or scientific truth.
- **Next gate:** Run focused W27.31/W27.32 tests and all required exact-head CI; merge only if every required check passes on the unchanged head.


## 2026-12-25 implementation update — Paper 1 six-problem packet integrity audit

### Cross-check persistent workspace, candidate, and independent-reproduction request records
- **Implementation:** IMPLEMENTED on branch `research/paper1-six-problem-packet-audit`; exact-head CI pending.
- **Files:** `scripts/audit_paper1_six_problem_packets.py`, `tests/test_paper1_six_problem_packet_audit.py`, and `docs/PAPER1_SIX_PROBLEM_PACKET_INTEGRITY_AUDIT.md`.
- **Capability:** Audits all six campaign triples for canonical IDs, candidate/request/workspace links, unrestricted-research status, explicit known gaps and falsifiers, no-premature-claim-promotion state, unassigned reviewer identity, pending external independence confirmation, and no argument digest for an unsubmitted argument.
- **Validation:** Adds tests for a complete six-campaign fixture, cross-campaign link corruption, fabricated reviewer identity, and premature claim promotion. No mathematical proof or reproduction is fabricated.
- **Limitations:** Structural repository consistency only; does not validate mathematical arguments, official statement fidelity, reviewer identity, conflicts, or organizational independence.
- **Next gate:** Run the audit against the actual six committed packet sets, resolve any inconsistencies, then pass exact-head CI before merge.



## 2026-12-25 implementation update — W27.33 circuit-breaker wrapper contention assurance

### W27.33 — Verify single half-open probe through the complete acquisition wrapper
- **Implementation:** IMPLEMENTED on branch `feat/w27-33-circuit-breaker-wrapper-contention`.
- **Files:** `tests/test_w27_33_circuit_breaker_wrapper_contention.py` and `docs/W27_33_CIRCUIT_BREAKER_WRAPPER_CONTENTION.md`.
- **Capability under test:** Twelve concurrent acquisition calls share one W27.31 breaker after cooldown. The admitted half-open call is held inside the injected connection factory while the other eleven callers complete. The test requires exactly one connection-factory invocation, one accepted acquisition, eleven fail-closed rejections, no worker exceptions, and a final CLOSED state after the HTTP 200 probe.
- **Scope:** Test-only integration assurance; no runtime policy changes and no live network I/O. Complements W27.32's direct state-machine contention test by exercising the complete acquisition wrapper.
- **Limitations:** In-process fake-connection test only. Does not establish cross-process/distributed coordination, restart durability, real-network behavior, source identity, DNS authenticity, evidence relevance, operational independence, trusted time, or scientific truth.
- **Next gate:** Run the focused W27.31–W27.33 tests and every required exact-head CI check; merge only if all pass on the unchanged head.
- **Owner:** IMIA maintainers.
- **Last updated:** 2026-12-25.



## 2026-12-25 implementation update — W27.34 stale circuit-breaker outcome fencing

### W27.34 — Prevent pre-open in-flight outcomes from undoing a newer circuit state
- **Implementation:** IMPLEMENTED on branch `feat/w27-34-circuit-breaker-stale-outcome-guard`.
- **Files:** `src/imia/w27_31_host_circuit_breaker.py`, `tests/test_w27_31_host_circuit_breaker.py`, `docs/W27_31_HOST_CIRCUIT_BREAKER.md`.
- **Capability:** Each admitted connection attempt receives a per-host generation token. Opening or closing the circuit advances the generation. Success, retryable failure, or neutral outcomes from older generations are ignored. This prevents a late success from a request admitted while CLOSED from clearing a newer OPEN state, and prevents stale failures from extending a newer cooldown.
- **Validation target:** Deterministic tests cover late success after OPEN, stale failure after OPEN, and successful current-generation half-open recovery. Exact-head CI pending.
- **Limitations:** In-process generation fencing only; no cross-process/distributed coordination or durable breaker state. It does not authenticate sources, DNS, evidence relevance, operational independence, trusted time, or scientific truth.
- **Next gate:** Pass all required exact-head CI checks and verify existing retry, cancellation, half-open, and wrapper contention behavior remains unchanged.
- **Owner:** IMIA maintainers.
- **Last updated:** 2026-12-25.


## 2026-12-25 implementation update — W27.39 half-open neutral factory recovery

### W27.39 — Release a half-open probe when connection construction fails neutrally
- **Implementation:** IMPLEMENTED on branch `test/w27-39-half-open-neutral-factory-regression`; exact-head validation pending.
- **Files:** `tests/test_w27_39_half_open_neutral_factory.py` and `docs/W27_39_HALF_OPEN_NEUTRAL_FACTORY.md`.
- **Capability under test:** Exercises a non-retryable exception raised by the injected connection factory after the breaker admits a half-open probe. The wrapper must fail closed, release the probe slot without counting an availability failure, retain HALF_OPEN state, and admit a later successful HTTP 200 recovery probe.
- **Scope:** Deterministic test-only integration coverage using a fake factory, fake connection, and injected monotonic clock; no runtime behavior change and no live network I/O.
- **Limitations:** Does not validate real connection establishment, network conditions, distributed coordination, durable state, source identity, evidence authenticity, or scientific truth.
- **Next gate:** Run W27.31–W27.39 focused regressions and every required exact-head CI check; merge only if all required checks pass on the unchanged head.
- **Owner:** IMIA maintainers.
- **Last updated:** 2026-12-25.


## 2026-12-25 implementation update — W27.40 half-open retryable factory failure

### W27.40 — Reopen the circuit when half-open connection construction times out
- **Implementation:** IMPLEMENTED on branch `test/w27-40-half-open-retryable-factory-regression`; exact-head validation pending.
- **Files:** `tests/test_w27_40_half_open_retryable_factory.py` and `docs/W27_40_HALF_OPEN_RETRYABLE_FACTORY.md`.
- **Capability under test:** Exercises a retryable socket timeout raised by the injected connection factory after half-open admission. The wrapper must fail closed, count the availability failure, reopen the circuit for a fresh cooldown, and block further factory invocations while OPEN even when the acquisition policy permits additional attempts.
- **Scope:** Deterministic process-local wrapper test using an injected monotonic clock and fake factory; no runtime behavior change or live network I/O.
- **Limitations:** Does not validate real socket behavior, network conditions, distributed coordination, durable state, source identity, evidence authenticity, or scientific truth.
- **Next gate:** Pass focused W27.31–W27.40 regressions and all required exact-head CI checks; merge only if every required check passes on the unchanged head.
- **Owner:** IMIA maintainers.
- **Last updated:** 2026-12-25.
