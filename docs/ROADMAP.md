# Roadmap

## Completed foundations

- [x] Versioned shared scientific-system contract.
- [x] Graph topology and observed-versus-target gap analysis.
- [x] Bounded hypothesis templates with explicit proposed status.
- [x] Evidence-gated claim lifecycle.
- [x] Typed evidence provenance record and initial SI unit registry.
- [x] Initial metadata adapters for mathematics, physics, chemistry, biology, and engineering.
- [x] Typed observations, evidence traceability, calibration records, and first-order independent-component uncertainty budgets.
- [x] Covariance-aware first-order uncertainty propagation with nonlinear-model safeguards.
- [x] Calibration validity and uncertainty-budget dimensional checks in observation traceability.
- [x] Deterministic bounded integer optimization vertical slice: registration, TOPOS/UMDG representation, MMRE method selection, ADE candidate generation, FVIE checks, and RSMI artifact persistence.
- [x] Versioned computational experiment records, retained digests, audit-chain validation, and deterministic replay for the bounded integer workflow.

## Next

1. Add signed source authentication, versioned registries, and benchmark datasets.
2. Add domain-specific validators and cross-domain semantic mapping contracts.
3. Add formal verification adapters for narrowly encoded propositions.
4. Add larger optimization backends only with explicit solver provenance, deterministic configuration, and independent result checking.
5. Expand replay to additional deterministic workflow types only after defining their execution contracts and reproducibility boundaries.

## Release discipline

A completed calculation means only that the declared mathematical model and assumptions were applied. It does not establish that the model, data, calibration, or scientific interpretation is correct. Run the full test suite and independent review before changing release disposition from HOLD.


## Topological Intelligence Core (implemented increment)

- [x] Add `imia.tic` as an additive target-relative gap-intelligence module.
- [x] Add configurable GSI with validated weights and separate components.
- [x] Record stable missing/unexpected node and edge gaps plus constraint mismatches.
- [x] Surface evidence, contradiction, uncertainty and dependency-impact coverage.
- [x] Generate non-executing, human-review-gated gap-resolution plans.
- [x] Add finite simplicial-complex validation and GF(2) Betti-number calculation.
- [x] Add finite filtered-complex persistent homology over GF(2) with validation of face closure and filtration monotonicity.
- [x] Add focused TIC unit tests and benchmark protocol documentation.
- [x] Include TIC diagnostics and resolution plan in the end-to-end analysis report.

## TIC next validation gates

1. Run the complete repository test and lint suites on the integration branch.
2. Benchmark the new finite persistent-homology implementation against independent reference fixtures; add an optimized backend only when justified.
3. Calibrate GSI components and weights on held-out, domain-stratified benchmarks.
4. Integrate registered evidence IDs and uncertainty budgets through explicit adapters.
5. Add blinded defect-injection and independent reproduction reports.
6. Keep causal, autonomous and laboratory capabilities disabled until their
   assumptions, permissions, execution budgets and independent validation gates exist.


## TIC point-cloud filtration increment

- [x] Add deterministic Euclidean and Manhattan Vietoris-Rips filtration construction.
- [x] Remove the hard-coded dimension ceiling; support requested dimensions through n-1 and full-dimensional mode.
- [x] Add configurable point, pairwise-distance, candidate-simplex, and emitted-simplex budgets; fail closed rather than return partial filtrations.
- [x] Report intentional dimension truncation and computation completeness.
- [x] Connect the filtration output to the existing persistent-homology routine in tests.
- [ ] Benchmark against independent point-cloud and persistence fixtures before considering broader defaults or optimized backends.


## TIC persistence-diagram comparison increment

- [x] Add exact bottleneck distance in the L-infinity metric, dimension by dimension.
- [x] Match finite classes to the diagonal at half persistence.
- [x] Require essential classes to match essential classes in the same dimension; report infinite distance for count mismatch.
- [x] Preserve uncertainty as unknown unless per-interval coordinate-error bounds are supplied.
- [x] Report conservative distance bounds when both uncertainty sequences are provided.
- [ ] Validate against independent persistence-diagram reference fixtures and broader adversarial matching cases.


## TIC persistence stability increment

- [x] Compare baseline persistence diagrams with caller-supplied perturbation reports.
- [x] Summarize finite-ensemble bottleneck-distance sensitivity and preserve infinite distances.
- [x] Track observed-to-target diagram discrepancy across the same perturbation ensemble.
- [x] Keep perturbation summaries empirical; no probability, confidence interval, or universal stability claim.
- [ ] Validate perturbation behavior against independently generated point-cloud fixtures and mathematically specified perturbation bounds.


## Independent persistence reference validation

- [x] Compare tiny finite persistence diagrams against an exhaustive augmented-assignment oracle.
- [x] Check a same-index Euclidean point-cloud perturbation fixture against the \(2\epsilon\) filtration perturbation bound.
- [x] Compare 120 seeded randomized tiny finite diagrams against the exhaustive assignment oracle (up to three intervals per diagram).
- [x] Add a dependency-free analytic four-dimensional Vietoris-Rips/persistence fixture; external-library cross-check remains outstanding.
- [x] Add a theorem-backed same-index Euclidean full Vietoris-Rips perturbation bound with explicit assumptions.
- [x] Validate full-dimensional (R^4) point-cloud enumeration and GF(2) persistence against an exact analytic simplex fixture.
- [x] Add an optional GUDHI CI job comparing complete small-fixture Rips filtrations and positive-persistence diagrams.
- [x] Cross-check 24 deterministic randomized Euclidean point clouds against GUDHI for complete filtrations and positive persistence bars.
- [x] Add adversarial GUDHI fixtures for duplicate points, collinearity, exact edge-threshold cutoffs, and symmetric filtration ties.
- [x] Independently validate Manhattan-metric filtrations and positive persistence bars using an explicit L1 simplex enumerator plus GUDHI's generic simplex-tree persistence reducer (not its Euclidean RipsComplex).
- [x] Extend bounded randomized reference cases to clouds of up to 10 points and 3 coordinate dimensions.
- [x] Add the reproducible runtime/memory benchmark harness; investigate optimized backends only if measurements demonstrate a need.


## Performance and scalability validation

- [x] Add an opt-in deterministic TIC benchmark for filtration construction,
  persistence reduction, and the combined pipeline, recording runtime,
  `tracemalloc` peak memory, workload size, and environment metadata.
- [ ] Verify the first scheduled Linux/Windows baseline collection and review its raw JSON artifacts; preserve reports for reproducibility.
- [ ] Profile larger bounded complexes and identify measured time/memory
  bottlenecks before selecting an optimization.
- [ ] Re-run independent GUDHI equivalence fixtures after any backend
  optimization; retain the pure-Python reference implementation as an oracle.


- [x] Add a strict TIC benchmark JSON validator/comparator with workload and methodology matching, environment-drift reporting, and explicit candidate/baseline ratios.
- [ ] Collect actual Linux/Windows benchmark artifacts and review paired results before optimization.

- [x] Preserve individual TIC benchmark repetitions and report robust median absolute deviation when raw samples are available.


- [x] Validate TIC benchmark raw-sample counts, methodology repeat counts, and summary-statistic consistency before comparison.


- [x] Record and validate each TIC benchmark case's effective random seed; retain deterministic seed derivation for older reports.

- [x] Record benchmark source revision and preserve baseline/candidate revision provenance in comparisons; keep legacy reports readable.


- [x] Record deterministic per-case seeds and source revision in opt-in TIC profiling reports, with CLI regression coverage.


## TIC GSI weight-sensitivity diagnostics

- [x] Add per-gap ranking sensitivity under caller-supplied alternative weight scenarios.
- [ ] Calibrate aggregate GSI weights on held-out, domain-stratified benchmark datasets; sensitivity diagnostics alone are not calibration.


## TIC held-out priority evaluation

- [x] Add a deterministic evaluator for caller-supplied GSI weight scenarios against human-labelled gap priorities.
- [x] Require disjoint train/validation/test case IDs and report only the explicitly requested validation or test split (test by default).
- [x] Report per-case Spearman rank correlation, top-k overlap, macro summaries, and domain-stratified metrics with explicit tie handling.
- [ ] Collect independently curated, blinded, domain-stratified human-priority datasets before attempting any empirical weight fitting or calibration.
- [ ] Lock candidate weights using training/validation data and evaluate the final candidate on a previously untouched test set; publish annotation protocol and inter-rater agreement.


## TIC human annotation reliability

- [x] Publish a versioned 1–5 ordinal gap-urgency annotation schema and anchored rubric.
- [x] Add overall and domain-stratified quadratic ordinal Krippendorff-style alpha with missing-rating and zero-expected-disagreement handling.
- [x] Document blind independent annotation, rationale/evidence capture, and immutable adjudication practices.
- [x] Publish a versioned batch-manifest schema capturing preregistration, blinding, randomization, frozen-context hash, missingness, immutability, and privacy controls.\n- [x] Add CI validation for annotation and batch-manifest JSON Schemas, including negative governance-drift cases.\n- [x] Add a CLI to validate JSONL annotation batches against their manifest, verify frozen-context digests, report missingness/domain coverage, and compute ordinal agreement only when minimum coverage is met.\n- [x] Add deterministic CLI and provenance regression tests; exclude annotator identities and rationales from generated reports.\n- [x] Publish a pilot protocol covering immutable raw data, separate adjudication, privacy, missingness, and train/validation/test custody.\n- [x] Add a split/custody manifest schema and validator for exact item coverage, source-batch role declarations, and leakage-group isolation across train/validation/test.\n- [ ] Recruit qualified independent annotators and measure agreement on a blinded pilot across multiple scientific domains.\n- [x] Add Ed25519-signed source-batch registers and reconcile registered roles plus exact original batch-manifest/annotation-export digests against split custody; trust roots remain externally provisioned.\n- [x] Add a signed two-event held-out test ledger binding authorization, locked candidate, preregistered protocol/metrics, test inventory, and final report digests.\n- [x] Add a signed append-only registry verifier that detects duplicate split and ledger registrations within a supplied history snapshot.\n- [x] Add an SQLite transactional registry with unique split/ledger constraints, serialized write transactions, signed entries, hash chaining, and append-only update/delete guards for clients using one authoritative database.\n- [ ] OPTIONAL — defer until after publication and commercialization: consider deploying a central multi-host transactional service and controlled test-set access with immutable external audit storage. This is not a pre-publication release requirement; revisit only if post-publication operations justify it. The existing SQLite registry remains a local reference implementation and does not prevent copied-database forks, administrator replacement, or unrecorded data access.
- [ ] Revise ambiguous rubric anchors before building a held-out calibration corpus; preserve the original pilot ratings and rubric version.


## UMRE-Ω mathematical reasoning expansion

- [x] Add exact integer-coefficient multivariate polynomial evaluation.
- [x] Add finite-box nonlinear polynomial equality/inequality constraints and min/max objectives.
- [x] Add fail-closed state budgets and independent full-domain re-enumeration.
- [x] Add finite-domain universal-claim counterexample search with explicit non-proof status.
- [x] Add exact rational polynomial normalization, arithmetic, differentiation, evaluation, and canonical equality.
- [x] Add a dependency-free, separately implemented sparse-Q oracle with 160 seeded randomized differential cases for normalization, addition, multiplication, differentiation, and evaluation.
- [ ] Add external CAS/reference-oracle comparisons and adversarial boundary fixtures.
- [ ] Add supported-theory SMT/SAT adapters with independently checkable certificates.
- [ ] Add interval arithmetic and validated continuous nonlinear equation solving.
- [ ] Add continuous nonlinear optimization with explicit local/global guarantee classes.
- [ ] Expand conjecture workbench with formal statement objects, proof-obligation graphs, theorem dependencies, and Lean proof artifacts.
- [ ] Preserve undecidability boundaries and prohibit promotion from bounded computation to universal proof.

## Advanced intelligence development

- [ ] W25 — Scientific Memory and Knowledge Evolution: append-only scientific records, lineage, theory revisions and durable retrieval. See [ADVANCED_INTELLIGENCE_ROADMAP.md](ADVANCED_INTELLIGENCE_ROADMAP.md).
- [ ] W26 — Active Learning and Experimental Intelligence: expected-information-gain experiment recommendations under explicit likelihood, cost, risk and approval constraints.
- [ ] W27 — Adaptive Scientific Reasoning: competing-model evaluation with proper predictive scores, conditional posterior weights, counterexamples and prospective validation.

The initial W25–W27 engine slice merged in PR #687 (merge commit `cf3629f1e6e18de22da4ff4d135168a89df6f3da`; 13/13 exact-head checks passed). W25.6 indexed retrieval and W26.6 prior/likelihood sensitivity merged in PR #688 (merge commit `7010795cff5725298964f562c1813db1e81c0e95`; 13/13 exact-head checks passed). W25.7 controlled deterministic export/import, schema-version validation, lineage validation, and post-import integrity verification are proposed in PR review; an operational isolated backup/restore drill and future-version migration adapters remain outstanding. W25–W27 remain incomplete until all listed acceptance gates and independent scientific evaluations pass.



## General-purpose theorem proving (GTP)

- [x] GTP-01 — Add versioned universal theorem contract, explicit scope/quantifiers/assumptions/dependencies/proof obligations, deterministic digest, and copy-on-write adapter into the existing ProofRegistry.
- [ ] GTP-01 acceptance — exact-head unit/JSON-schema CI, adversarial review, and independent reproduction.
- [ ] GTP-02 — Human-reviewed theorem-to-Lean formalization adapter with exact statement/assumption/import binding.
- [x] GTP-03 — Bounded candidate-stream orchestration with theorem-digest binding and verifier-gated acceptance; full tactic generation/search strategies remain pending.
- [x] GTP-04 — Finite counterexample adapter with explicit finite scope and non-proof status; symbolic/SMT falsification remains pending.
- [x] GTP-05 — Immutable digest-addressed lemma catalogue and deterministic lexical retrieval; source authentication and semantic retrieval remain pending.
- [x] GTP-06 — Read-only artifact/digest/theorem/axiom consistency audit; independent kernel replay and governance integration remain pending.
- [x] GTP-07 — Outcome aggregation and domain-stratified benchmark interface; independent multi-domain corpus and evaluation remain pending.

GTP-01 is implemented in branch `feat/general-purpose-theorem-contract-v1`; verification is pending. It is a theorem representation/registration contract, not a general-purpose theorem prover.


### GTP-02 — reviewed theorem-to-Lean binding (IMPLEMENTED; VERIFICATION PENDING)

- [x] Add a review-gated adapter binding the GTP-01 theorem-contract digest, exact proposition, assumptions, dependencies, Lean source digest, and imports.
- [x] Reuse the existing guarded Lean sublemma runner; do not create a parallel compiler runner or proof registry.
- [x] Keep statement fidelity explicitly human-attested rather than machine-proved; keep claim promotion and registry mutation disabled.
- [ ] Execute GTP-02 tests and Ruff on the exact PR head; inspect actual CI step results.
- [ ] Perform adversarial review and independent reproduction of the binding contract.
- [ ] Add reviewed-manifest JSON Schema and durable formal-check evidence integration only after exact contract and runner behavior are verified.

### GTP-03–GTP-07 parallel engine slice (IMPLEMENTED; VERIFICATION PENDING)

- [x] Add bounded proof-search orchestration that accepts only verifier-reported Lean acceptance and records bounded outcomes separately.
- [x] Add finite counterexample adapter over the existing finite checker; finite passes cannot prove universal claims.
- [x] Add immutable digest-addressed lemma catalogue with deterministic lexical retrieval.
- [x] Add read-only proof-artifact consistency/axiom audit with fail-closed missing-axiom handling.
- [x] Add domain-stratified search-outcome benchmark aggregation.
- [ ] Execute exact-head GTP focused tests, Ruff, and compile checks; inspect CI step results.
- [ ] Add a real proof-search backend and Lean-kernel integration with bounded resource controls.
- [ ] Add symbolic/SMT counterexample engines and independently checkable certificates.
- [ ] Establish authenticated source provenance and reviewer-approved lemma dependency import.
- [ ] Implement independent Lean replay/kernel verification and connect approved evidence to CampaignEvidenceRegistry/TECT-X without duplicating authority.
- [ ] Build independently curated, multi-domain benchmark corpus and publish reproducible baseline results.


### GTP-03–GTP-07 repair and eventuality hardening (IMPLEMENTED; EXACT-HEAD VERIFICATION PENDING)

- [x] Correct the bounded-search regression oracle: distinguish exact stream exhaustion from a real over-budget stream; preserve the implementation's status semantics.
- [x] Record candidate-stream exceptions, verifier exceptions, malformed candidates, and unserializable verifier records without promoting results.
- [x] Validate immutable lemma record digests on registration and retrieval; reject duplicate IDs and tampered records.
- [x] Add a component-scoped eventuality matrix, machine-readable catalog, and JSON Schema. Canonical taxonomy mapping and lifecycle ownership remain pending.
- [x] Expand adversarial/boundary tests for finite-search limits, predicate failures, lemma tampering, audit mismatch, and benchmark invalid inputs.
- [ ] Re-run focused GTP workflow, Ruff, GTP tests, and module compilation on the final exact head; inspect every step log.
- [ ] Re-run aggregate CI and curriculum-evidence workflows; classify no-job/unknown outcomes separately from source failures.
- [ ] Add dedicated missing-artifact, malformed-axiom, finite-no-counterexample, invalid catalogue limit, and benchmark domain tests.
- [ ] Connect event records to existing durable event/evidence authorities and TECT-X; no parallel registry.
- [ ] Implement independent Lean kernel replay, proof provenance authentication, resource/cancellation supervision, and restart/recovery only through approved existing architecture.
- [ ] Reconcile PR #1130's stacked base with PR #1124 and revalidate downstream PRs before merge.
