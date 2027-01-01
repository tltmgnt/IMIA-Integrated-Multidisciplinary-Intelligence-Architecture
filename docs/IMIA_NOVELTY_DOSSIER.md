# IMIA Ω Novelty and Comparative Validation Dossier

**Status:** proposed architectural contributions; comparative novelty validation not yet completed  
**Baseline repository:** `tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture`  
**Status date:** 2026-12-31  
**Decision rule:** implementation and passing software tests do not establish scientific novelty, research effectiveness, or superiority.

## 1. Purpose and claim discipline

This dossier defines falsifiable claims about the architecture, maps them to existing components and relevant prior art, and specifies comparative experiments that could strengthen, narrow, or reject each claim.

The defensible position is not that IMIA invented autonomous laboratories, topological data analysis, provenance, theorem proving, or agentic research. Those are established research and engineering areas. The principal hypothesis is that IMIA's combination of **target-relative research-gap navigation, an expandable research frontier, traceable evidence, independent verification, and governed claim-state transitions** may provide a reusable assurance architecture across scientific and engineering workflows.

All novelty claims remain hypotheses until evaluated against current, competitive baselines by reviewers independent of the implementation team. A feature inventory is not a novelty proof.

### 1.1 Claim vocabulary

Use these labels in papers, product materials, benchmark reports, and release notes:

- **Implemented:** code or a documented interface exists at a named repository revision.
- **Tested:** a named test suite passed at a named revision; scope is limited to those tests.
- **Cross-checked:** a separate implementation or method agrees on a declared test domain.
- **Reproduced:** an independently provisioned party reran a retained protocol and obtained the reported result.
- **Human-reviewed:** a qualified reviewer assessed a specified artifact and recorded scope, conflicts, and decision.
- **Accepted:** the applicable TECT-X evidence gates and required human authorization were satisfied.
- **Novelty-supported:** a preregistered comparative evaluation supports a narrowly worded claim against named baselines and within a declared scope.

Never collapse these states. In particular, a green CI run, a Lean build, a provenance digest, or a model-generated explanation is not by itself independent reproduction or novelty acceptance.

## 2. Prior-art boundary and reference registry

The registry below is a starting point, not an exhaustive literature review. It records relevant adjacent work so IMIA claims are framed as integration and testable differentiation rather than invention of the underlying fields. Before publication, update each entry with exact version/DOI, access date, and a reviewer-confirmed relevance assessment.

| ID | Prior-art area and representative work | What the prior art already establishes | IMIA differentiation hypothesis to test |
|---|---|---|---|
| PA-01 | Self-driving laboratories; 2026 *Nature Reviews Chemistry* review, “The past, present and future of self-driving laboratories” | Autonomous experiment planning/execution and AI/robotics laboratory platforms are established and evolving | Whether a common claim/evidence governance contract can span physical, computational, and formal research without conflating their evidence types |
| PA-02 | Atlas, “A brain for self-driving laboratories,” *Digital Discovery* (2025) | Experiment prioritization and decision support for self-driving labs | Whether TGA-Ω obligations and BURA-Ω frontier planning improve traceability and measured research utility over experiment-selection baselines |
| PA-03 | AutoLabs, “Cognitive multi-agent systems with self-correction for autonomous chemical experimentation,” *Scientific Reports* (2026) | Multi-agent systems can translate scientific tasks into executable laboratory protocols | Whether TECT-X prevents unsupported claim promotion and stale-evidence use across heterogeneous agent workflows |
| PA-04 | Topological data analysis libraries and methods: GUDHI, Ripser, Mapper and persistent-homology literature | Persistent homology and topological data analysis are established mathematical/computational methods | Whether TGA-Ω links structural discrepancies to explicit research obligations and downstream evidence decisions better than analysis-only workflows |
| PA-05 | W3C PROV-O; MLflow/ML pipeline provenance; RO-Crate and workflow provenance tooling | Provenance vocabularies and workflow lineage are established | Whether IMIA's dependency-aware evidence lifecycle adds useful revalidation and claim-state governance beyond provenance capture |
| PA-06 | Lean 4 and Mathlib | Kernel-checked formal proof and large formal mathematical libraries are established | Whether IMIA improves traceability from informal research claims and assumptions to formal statements, dependencies, independent review, and accepted claim states |
| PA-07 | Bayesian optimization, active learning, and information-gain experiment design | Methods for selecting informative experiments under constraints are established | Whether research-gap and epistemic-state inputs improve selection quality under matched budgets |
| PA-08 | Agentic research, coding agents, human-in-the-loop approval, and audit-log systems | Multi-agent orchestration, tool use, authorization, testing, and audit trails are active areas | Whether one evidence contract and exact-revision revalidation policy improves reliability across research and engineering agents |
| PA-09 | Scientific knowledge graphs and domain ontologies | Typed scientific entities and relationships support data integration and traceability | Whether explicit links among gaps, hypotheses, experiments, proofs, findings, and TECT-X decisions materially improve audit/replay tasks |

### 2.1 Reference links

- W3C PROV-O: https://www.w3.org/TR/prov-o/
- GUDHI project and documentation: https://gudhi.inria.fr/
- Ripser project: https://github.com/Ripser/ripser
- Lean: https://lean-lang.org/
- Mathlib: https://github.com/leanprover-community/mathlib4
- RO-Crate: https://www.researchobject.org/ro-crate/
- MLflow: https://mlflow.org/docs/latest/
- Atlas paper record: https://doi.org/10.1039/D4DD00303A

The self-driving-laboratory and AutoLabs entries above are identified by title and venue/year for discovery and verification. Their exact bibliographic metadata must be checked against publisher records before formal citation. Do not infer that this short registry represents exhaustive prior-art coverage.

## 3. Registered novelty hypotheses

The claim IDs are stable identifiers for evaluation and evidence binding. Each claim must be narrowed if a baseline performs equivalently or if the claimed integration is not present in the tested release.

### N1 — Unified epistemic governance across workflows

**Claim hypothesis:** IMIA provides a common, explicit state-governance model that distinguishes proposals, evidence-supported findings, contradictions, counterexamples, missing evidence, verification, independent reproduction, human review, and acceptance across research and engineering workflows.

**Existing components:** ResearchOS/TECT-X; TIC findings; scientific knowledge graph; proof/evidence registries; engineering-agent commit-bound evidence and transition gates.

**Novelty boundary:** Governance, audit logs, human approval, and provenance each exist in prior systems. The candidate contribution is their integrated, dependency-aware use as a shared claim-state control plane, not invention of governance itself.

**Falsifiers:** ordinary workflow baselines achieve equivalent invalid-promotion prevention, stale-evidence rejection, and audit reconstruction; state labels cannot be consistently enforced across modules; or the implementation relies only on caller assertions without adequate verification.

**Required evidence:** adversarial transition suite; stale-revision and cross-workstream tests; independent audit of decision records; benchmark against at least two materially different governance baselines.

### N2 — Target-relative gap analysis as research navigation

**Claim hypothesis:** TGA-Ω converts differences between a declared current system and target into typed, reviewable structural, conceptual, derivational, computational, and epistemic obligations that can guide follow-up research.

**Existing components:** scientific-system contracts, target-relative comparison, recursive TGA decomposition, TIC findings and gap-resolution planning.

**Novelty boundary:** Gap analysis, diagnostics, issue tracking, and scientific workflow planning are not new. The hypothesis concerns the traceable mapping from target-relative discrepancies to explicit obligations and later evidence.

**Falsifiers:** reviewers cannot reliably identify the same gaps; TGA does not improve recall/precision or prioritization over expert issue lists and domain-specific baselines; or gap scores are presented as calibrated quantities without validation.

**Required evidence:** blinded expert-labeled benchmark, inter-rater agreement, precision/recall, severity calibration where claimed, and downstream task utility.

### N3 — Open research frontier with bounded execution

**Claim hypothesis:** BURA-Ω permits an expanding research scope while requiring each execution cycle to remain finite, budgeted, policy-controlled, and auditable.

**Existing components:** BURA frontier contracts, finite cycle budgets, research queues, campaign orchestration and execution/approval controls.

**Novelty boundary:** Open-ended planning and bounded scheduling are known concepts. The hypothesis is the specific coupling of frontier expansion to evidence obligations and governed finite execution.

**Falsifiers:** frontier expansion produces no measurable improvement over a fixed queue under equal budgets; resource limits can be bypassed; or plans are described as completed research.

**Required evidence:** equal-budget comparisons, useful validated findings per resource unit, safe-stop/recovery tests, and complete planned-versus-actual execution records.

### N4 — Research-to-evidence continuity and dependency revalidation

**Claim hypothesis:** IMIA can preserve traceable links among research gaps, hypotheses, experiments, computational artifacts, formal proofs, claims, reviews, and dependency changes, enabling targeted revalidation.

**Existing components:** scientific knowledge graph, TIC finding schema, evidence registries, experiment records, Lean metadata, dependency reconciliation, and engineering-agent commit-bound evidence.

**Novelty boundary:** Provenance graphs and dependency systems are established. The hypothesis is end-to-end continuity across heterogeneous evidence types and claim-state consequences.

**Falsifiers:** auditors cannot reconstruct a claim's inputs and decisions; stale dependencies are not detected; replay cannot reproduce declared software artifacts; or graph links are mistaken for proof of source authenticity or scientific truth.

**Required evidence:** blind audit/reconstruction tasks; mutation tests; dependency-change challenge suite; independently provisioned replay of selected computational workflows.

### N5 — Formal and empirical assurance without evidence conflation

**Claim hypothesis:** IMIA can coordinate formal proof artifacts and empirical evidence under one governance layer while preserving the different semantics and limits of each.

**Existing components:** Lean/Mathlib adapters, proof registries, experiment specifications, ALR simulation and runtime assurance, claim/evidence graph and TECT-X gates.

**Novelty boundary:** Formal verification and laboratory automation are established independently. Their coexistence in one architecture is not by itself novel.

**Falsifiers:** formal proof status is treated as empirical validation, synthetic readings as observations, or empirical evidence as a proof of a universal theorem; statement-fidelity or measurement provenance cannot be audited.

**Required evidence:** typed cross-modal claim fixtures, adversarial conflation tests, reviewer assessment of formal-statement fidelity, and separate acceptance criteria for mathematical and empirical evidence.

### N6 — Cross-disciplinary structural transfer with receiving-domain validation

**Claim hypothesis:** IMIA's mapping workflow can propose structural correspondences while requiring explicit receiving-domain semantics, predictions, and independently sourced observations before accepting transfer claims.

**Existing components:** domain adapters, caller-supplied source-to-target mappings, compatibility triage, receiving-domain hypotheses and evidence links.

**Novelty boundary:** Ontology alignment, transfer learning, analogy, and cross-domain knowledge graphs are established. Candidate differentiation is explicit separation of structural resemblance from validated transfer.

**Falsifiers:** transfer claims are accepted from similarity alone; held-out performance does not beat simple mapping baselines; or false-transfer rates are unacceptable.

**Required evidence:** blinded held-out domain pairs, negative controls, expert adjudication, false-transfer reporting, and receiving-domain predictive tests.

### N7 — Shared assurance contracts for scientific and engineering agents

**Claim hypothesis:** A common evidence lifecycle can constrain both research agents and software-engineering agents, binding outputs to exact revisions, policies, validation evidence, independent challenge, and human authorization.

**Existing components:** Rust-first engineering controller, task event log, commit-bound evidence, campaign workstream contracts, injected agent/reviewer adapters and TECT-X transition gates.

**Novelty boundary:** Agent orchestration, CI, sandboxing, and human approval are known. The hypothesis is shared assurance semantics and evidence-binding behavior across materially different agent domains.

**Falsifiers:** agents bypass gates; evidence is not bound to the correct workstream or revision; independent review is not actually independent; or baseline agents achieve equivalent reliability at lower cost.

**Required evidence:** cross-domain adversarial challenge suite; exact-HEAD stale evidence tests; action/permission audit; independent reproduction; measured regression and unsupported-action rates.

## 4. Component-to-claim traceability

This table is a mapping of candidate support, not proof that the claims are fully implemented or validated.

| Component / artifact family | N1 | N2 | N3 | N4 | N5 | N6 | N7 |
|---|---:|---:|---:|---:|---:|---:|---:|
| TGA-Ω / TIC | partial | primary | partial | partial | — | partial | — |
| BURA-Ω / research frontier | partial | partial | primary | partial | — | — | partial |
| Scientific knowledge graph | primary | partial | partial | primary | partial | partial | partial |
| TECT-X / claim governance | primary | partial | partial | primary | primary | partial | primary |
| ALR-Ω | partial | partial | partial | primary | primary | — | partial |
| Lean / formal assurance adapters | partial | — | — | primary | primary | — | partial |
| Cross-domain mapping | — | partial | partial | partial | — | primary | — |
| Engineering agent / commit-bound evidence | primary | — | partial | primary | — | — | primary |

Before publication, replace “partial” with versioned implementation references, test IDs, and evidence artifacts. Remove any cell that cannot be substantiated.

## 5. Comparative evaluation program

All experiments must be preregistered before test-set inspection. Each protocol must pin repository commit, tool versions, datasets, baseline configurations, random seeds where applicable, budgets, inclusion/exclusion rules, metrics, statistical analysis, and stopping rules. Publish negative and inconclusive results.

| ID | Question | IMIA condition | Baseline / control | Primary measures |
|---|---|---|---|---|
| E1 Gap discovery | Does TGA improve gap identification? | TGA-Ω/TIC workflow | Expert issue list; conventional research-planning workflow | Gap precision/recall, reviewer agreement, time-to-actionable-obligation |
| E2 Research navigation | Does BURA improve research utility per budget? | BURA frontier selection | Fixed priority queue; standard active-learning/BO selector where applicable | Validated useful findings per compute/time/cost budget; unsafe/abandoned work |
| E3 Evidence governance | Does TECT-X prevent invalid state transitions? | TECT-X challenge suite | Ordinary agent logs and a conventional approval workflow | Invalid promotions, stale-evidence acceptance, missed contradictions, audit completeness |
| E4 Reproduction | Does evidence continuity improve independent replay? | IMIA provenance/dependency workflow | Conventional experiment tracking / workflow provenance | Independent replay success, reconstruction time, missing-input rate |
| E5 Formal assurance | Does integration improve theorem-to-claim traceability? | Lean + IMIA claim/provenance workflow | Lean-only artifact repository | Statement-fidelity findings, dependency completeness, reviewer audit time |
| E6 Laboratory research | Does ALR improve safe and useful experiment selection? | ALR planning/simulation workflow | Standard experiment-selection baseline | Information gain under equal budget, protocol validity, reproducibility; synthetic and physical results reported separately |
| E7 Domain transfer | Does receiving-domain validation reduce false transfer? | IMIA mapping + receiving-domain tests | Similarity-only mapping / expert mapping | False-transfer rate, held-out predictive performance, calibration where justified |
| E8 Agentic engineering | Does shared assurance improve engineering-agent reliability? | IMIA engineering controller | General coding agent with matched tools/budget | Regression rate, unsupported actions, stale evidence, exact-HEAD validation, recovery success |

### 5.1 Experimental controls

1. Use at least one conventional baseline and one strong current competitive baseline for each applicable experiment.
2. Match compute, time, tool access, context, data, and human-review budgets; disclose unavoidable mismatches.
3. Split development and held-out evaluation data before tuning. Prevent benchmark leakage.
4. Blind reviewers to condition where feasible. Record reviewer expertise and conflicts.
5. Include adversarial, ambiguous, missing-data, contradictory, stale-dependency, and negative-control cases.
6. Preserve all attempts, failed runs, dropped tasks, and negative results.
7. Report effect sizes and uncertainty, not only rankings or aggregate scores. Use suitable paired tests and multiplicity controls where multiple primary comparisons are made.
8. Have an independent party rerun the protocol from a clean environment and retained artifacts.
9. Separate simulated laboratory results from physical experiments; never pool them as if they were equivalent.
10. Publish benchmark limitations, protocol deviations, and cases where IMIA is worse than baseline.

### 5.2 Acceptance thresholds and decision rules

Do not invent a universal “10/10” score or choose thresholds after seeing results. Before collecting held-out data, the independent review panel must define for each experiment:

- a primary outcome and a smallest practically meaningful improvement;
- non-inferiority margins for safety, correctness, and reproducibility;
- maximum tolerable false-positive and invalid-transition rates;
- minimum sample size and power/precision rationale;
- uncertainty intervals and multiplicity handling;
- required subgroup/domain coverage;
- failure and stop criteria.

**Support** a claim only if its preregistered primary outcome meets the predeclared criterion, critical safety/non-inferiority constraints are met, and independent reproduction succeeds. **Narrow** a claim when support is limited to a subset of domains, tasks, or baselines. **Reject** it when the primary criterion fails, a critical safeguard fails, or independent reproduction cannot substantiate the reported result. **Inconclusive** is a valid outcome when evidence is insufficient.

## 6. Independent reviewer and governance policy

The implementation team must not be the sole authority for novelty acceptance.

### 6.1 Reviewer roles

Recruit reviewers with relevant expertise in:

1. mathematical research and formal verification;
2. topological data analysis and computational topology;
3. scientific method, experimental design, and reproducibility;
4. AI research agents and autonomous workflow evaluation;
5. software assurance, security, and distributed systems;
6. at least one application-domain scientist;
7. an independent chair responsible for conflicts, preregistration, and decision records.

One person may cover more than one specialty only when the panel records the coverage limitation. Reviewers must disclose employment, funding, authorship, financial, supervisory, and other material conflicts.

### 6.2 Independence requirements

- Reviewers must not be authors of the evaluated implementation or control the benchmark results.
- At least one evaluator must run the protocol in an independently provisioned environment.
- Baselines and scoring rules must be approved before held-out evaluation.
- The panel must be able to report dissent and minority opinions.
- Compensation, access, data exclusions, and protocol deviations must be disclosed.
- Reviewers assess bounded claims and evidence; they do not certify universal intelligence or scientific truth.

### 6.3 Decision record

Every novelty decision must preserve: claim ID and version; exact repository commit; protocol and dataset versions; baseline commits/configurations; reviewer identities or protected identifiers; conflict statements; raw result locations and digests; analysis script; deviations; dissent; decision; scope; and re-evaluation triggers.

A digest is an integrity aid, not proof of authorship or identity. Reviewer authentication requires a separately specified trust mechanism.

## 7. TECT-X novelty state machine

Novelty claims must use a separate registry or typed claim category so they cannot silently promote ordinary scientific claims.

| State | Meaning | Minimum evidence / transition condition |
|---|---|---|
| DRAFT | Claim wording is under development | Named owner and scope |
| REGISTERED | Claim and falsifiers are frozen for evaluation | Stable claim ID, prior-art boundary, component mapping |
| PREREGISTERED | Evaluation protocol is frozen | Baselines, datasets, metrics, thresholds, analysis, reviewers |
| IMPLEMENTED | Relevant capability exists at a named commit | Code/documentation references and exact revision |
| TESTED | Local/CI tests passed | Test IDs, commands, exact commit, outputs |
| EVALUATED | Held-out comparative study completed | Full results, baseline comparison, deviations, uncertainty |
| INDEPENDENTLY_REPRODUCED | Independent evaluator reproduced results | Environment, inputs, outputs, logs, provenance, reviewer record |
| HUMAN_REVIEWED | Independent panel assessed evidence and claim scope | Conflict declarations, review, dissent, decision |
| SUPPORTED | Evidence supports the narrowly scoped novelty claim | All predeclared gates pass |
| NARROWED | Only a reduced scope is supported | Revised claim with explicit supported domain |
| REJECTED | Evidence contradicts the claim or a critical gate fails | Preserved rationale and evidence |
| INCONCLUSIVE | Evidence cannot resolve the claim | Missing power, incomplete reproduction, or ambiguous results |

### 7.1 Mandatory invariants

- No transition from DRAFT/REGISTERED directly to SUPPORTED.
- IMPLEMENTED and TESTED do not imply EVALUATED.
- EVALUATED does not imply INDEPENDENTLY_REPRODUCED.
- A failed or stale dependency invalidates downstream novelty support pending revalidation.
- A changed implementation, benchmark, baseline, or claim scope triggers impact assessment and may require a new preregistration.
- Rejection, contradiction, and inconclusive outcomes are retained; they are not deleted to improve a score.
- Human review is not replaced by a model-generated approval.
- A novelty state does not promote a scientific theorem or empirical claim.

## 8. Release-readiness checklist

### Claim and literature readiness
- [ ] Each public novelty statement maps to one or more stable N-IDs.
- [ ] Prior-art search is updated through the publication cutoff and includes adjacent disciplines.
- [ ] Every cited work has publisher-verified bibliographic metadata.
- [ ] Claims explicitly distinguish integration, implementation, performance, and scientific discovery.
- [ ] No “first,” “only,” “unprecedented,” “universal,” or “state of the art” claim appears without adequate evidence.

### Implementation and evidence readiness
- [ ] Component-to-claim links identify exact paths, commits, and test IDs.
- [ ] Gaps between documented architecture and executable behavior are disclosed.
- [ ] Evidence sources, provenance, and reviewer independence are assessed separately.
- [ ] TECT-X stale-dependency and invalid-transition challenges are run.
- [ ] Negative results and known limitations are published.

### Comparative and independent readiness
- [ ] Protocols and thresholds were preregistered before held-out evaluation.
- [ ] Competitive baselines and matched budgets are justified.
- [ ] Held-out evaluation and uncertainty analysis are complete.
- [ ] Independent reproduction is complete and its artifacts are retained.
- [ ] Independent reviewers recorded conflicts, scope, dissent, and decision.

### Publication and product readiness
- [ ] Public claims are no stronger than the accepted evidence.
- [ ] Simulated and physical laboratory capabilities are clearly separated.
- [ ] Formal proof, empirical evidence, software tests, and human judgments are not conflated.
- [ ] Versioned dossier, benchmark protocols, artifacts, and limitations ship together.
- [ ] Re-evaluation triggers and ownership are assigned.

## 9. Current status and next actions

At dossier creation, this document registers hypotheses and evaluation protocols; it does **not** report completed novelty experiments, independent reproduction, or external acceptance.

| Work item | Status | Evidence required to advance |
|---|---|---|
| N1–N7 claim registry | DOCUMENTED / HYPOTHESES | Component references, falsifier coverage, independent scope review |
| Prior-art registry | STARTER SET / NOT EXHAUSTIVE | Publisher-verified metadata and broader search |
| E1–E8 protocols | SPECIFIED / NOT PREREGISTERED | Baselines, benchmark data, thresholds and independent panel approval |
| TECT-X novelty states | SPECIFICATION ONLY | Implemented registry/state validation and adversarial tests |
| Reviewer panel | NOT ENROLLED | Independent reviewer confirmations and conflict declarations |
| Comparative results | NOT RUN | Versioned reports and raw artifacts |
| Independent reproduction | NOT RUN | Independent evaluator's retained reproduction dossier |
| Novelty acceptance | NOT ACCEPTED | Panel decision under preregistered criteria |

### Immediate sequence

1. Add stable N1–N7 records to the research/claim registry without promoting them.
2. Bind each claim to exact implementation paths, test evidence, and known limitations.
3. Implement and adversarially test the novelty-specific TECT-X state machine.
4. Recruit the independent panel before freezing benchmarks and thresholds.
5. Preregister E1–E8 in staged groups; do not run all experiments with inconsistent baselines.
6. Publish results, including failures, and request independent reproduction.

**Current conclusion:** IMIA has a documented candidate architectural contribution in the integration of TGA-Ω, BURA-Ω, evidence/provenance continuity, independent verification, and TECT-X governance. Its distinctiveness, effectiveness, and novelty relative to the state of the art remain **UNVERIFIED** pending the evaluations above.
