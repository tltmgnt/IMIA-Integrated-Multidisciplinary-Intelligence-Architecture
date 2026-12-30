# IMIA Ω Novelty and Capability Register

**Register version:** 1.0  
**Assessment date:** 2026-12-30  
**Repository baseline:** `main` at branch creation  
**Register status:** Initial repository-grounded inventory; prior-art review and independent novelty determinations are pending.

## 1. Purpose and claim discipline

This register is the canonical index for IMIA's claimed technical contributions, implemented capabilities, research directions, and evidence gaps. It is intended to support engineering prioritization, publication planning, licensing diligence, and future intellectual-property review.

**A repository feature is not automatically a novel invention.** The register distinguishes:

- **Implemented foundation:** code or documented contracts exist; this label does not imply complete validation.
- **Implemented / locally tested:** implementation and local tests are documented; independent scientific validation may still be absent.
- **Independently cross-checked:** comparison against a separately implemented reference or external library is documented for the stated fixture scope.
- **In progress:** partial implementation or integration exists.
- **Planned / proposed:** architecture or work item is described, but implementation is not established.
- **Unknown:** available evidence is insufficient to assign a stronger status.

Novelty disposition is separately recorded as **not assessed** until a documented prior-art search and claim comparison exist. No item in this initial register is represented as patentable, first-of-kind, scientifically validated, or independently novel.

## 2. Executive architecture

IMIA's architectural thesis is a governed scientific-research lifecycle:

`observations → typed representation → structural/topological analysis → evidence and provenance → hypotheses → experiment/research planning → computational or physical execution under policy → independent verification → governed knowledge transition → reproducible research state`

The principal integration opportunity is the combination of multidisciplinary representation, topological gap analysis, evidence-linked reasoning, research orchestration, formal/software verification, provenance, and epistemic governance. The novelty of that combination remains a research question, not an established legal or academic conclusion.

## 3. Novelty clusters

### N-001 — Integrated multidisciplinary intelligence architecture
**Contribution:** A shared architecture for representing scientific systems and coordinating domain adapters, structural analysis, hypotheses, evidence, verification, and research artifacts.  
**Components:** IMIA Ω; ScientificSystem contract; typed graph representation; domain adapters; shared analysis/reporting pipeline.  
**Status:** Implemented foundation.  
**Evidence:** `docs/ARCHITECTURE.md`, `docs/ROADMAP.md`; repository source and tests must be linked at release time.  
**Boundary:** Shared representation does not establish semantic equivalence across disciplines or scientific correctness.  
**Next gate:** Map each architecture component to source paths, tests, maintainers, and accepted domain contracts.  
**Novelty:** Not assessed.

### N-002 — TGA-Ω / Topological Gap Analysis
**Contribution:** Target-relative comparison of observed and desired system structures, producing stable gap records and prioritization signals.  
**Components:** Missing/unexpected nodes and edges; constraint mismatches; weighted gap severity; dependency impact; evidence, contradiction, and uncertainty coverage; non-executing resolution plans.  
**Status:** Implemented foundation.  
**Evidence:** `docs/ROADMAP.md`; TIC and gap-analysis implementation/test suites.  
**Boundary:** A target mismatch is not proof that the target relation exists in nature. Caller-supplied targets and mappings may encode incorrect assumptions.  
**Next gate:** Held-out, domain-stratified evaluation and calibration of aggregate weights.  
**Novelty:** Not assessed.

### N-003 — Topological Intelligence Core (TIC)
**Contribution:** Integrates graph-gap diagnostics with finite homology, persistent homology, point-cloud filtrations, diagram comparison, and sensitivity analysis.  
**Components:** GF(2) Betti numbers; finite filtered complexes; Euclidean and Manhattan Vietoris–Rips construction; configurable dimension/resource bounds; bottleneck distance; essential-class handling; perturbation summaries.  
**Status:** Implemented bounded foundation; scale validation in progress.  
**Evidence:** `docs/ROADMAP.md`, `docs/ADVANCED_INTELLIGENCE_ROADMAP.md`; GUDHI comparisons on documented small/randomized/adversarial fixtures.  
**Boundary:** Small-fixture agreement does not establish large-scale performance, arbitrary-metric correctness, or universal scientific usefulness.  
**Next gate:** Review scheduled Linux/Windows raw benchmarks, profile larger bounded complexes, and retain the reference implementation as an oracle.  
**Novelty:** Underlying mathematical methods are established; any novelty claim must concern a specific implementation or integration and be supported by prior-art comparison.

### N-004 — Point-cloud uncertainty and persistence stability
**Contribution:** Explicitly separates deterministic coordinate-error bounds from empirical perturbation sensitivity and sampling uncertainty.  
**Components:** Typed uncertainty contract; coordinate-to-distance and filtration bounds; full-filtration bottleneck upper bound under stated assumptions; seeded bootstrap for a restricted sampling design; fail-closed uncertainty reporting.  
**Status:** Partial implementation; calibration/coverage evaluation pending.  
**Evidence:** `docs/ADVANCED_INTELLIGENCE_ROADMAP.md` W2.1–W2.6.  
**Boundary:** The documented (2\epsilon) bound applies only under its stated same-index/full-filtration assumptions; it is not a finite-cutoff theorem or a calibrated confidence interval.  
**Next gate:** Known-truth coverage/calibration studies on synthetic and blinded datasets with independent measurement references.  
**Novelty:** Not assessed.

### N-005 — Scientific knowledge graph and evidence-to-claim traceability
**Contribution:** Typed provenance relationships among sources, evidence, claims, models, experiments, verification events, and results.  
**Components:** Typed nodes/edges; upstream/downstream traversal; bounded deterministic paths; claim tracing; audit-bundle import; support/contradiction relations.  
**Status:** Implemented foundation.  
**Evidence:** `docs/SCIENTIFIC_KNOWLEDGE_GRAPH.md`.  
**Boundary:** Relationships are caller-supplied. A graph path is not causal proof, source authentication, or proof of claim truth.  
**Next gate:** Bind external source resolution, authenticity, evidence versioning, and semantic review to the graph.  
**Novelty:** Knowledge graphs and provenance are established; assess only the specific IMIA schema, workflow, and integration.

### N-006 — Higher-order TIC finding/evidence/claim integration
**Contribution:** Typed findings linked to datasets, observations, sources, calibration, uncertainty, claims, and hypotheses without automatically promoting claim status.  
**Components:** Versioned finding schema; digest validation; evidence-ID resolution; support/contradict/qualify/address relations; competing-link and reviewer-decision preservation.  
**Status:** Implemented foundation; semantic validation and source authenticity remain bounded.  
**Evidence:** `docs/ADVANCED_INTELLIGENCE_ROADMAP.md` W3.1–W3.4.  
**Boundary:** Registry linkage and digest consistency do not establish authentic measurement or scientific truth.  
**Next gate:** End-to-end tests using independently validated evidence fixtures and reviewer workflows.  
**Novelty:** Not assessed.

### N-007 — Multidisciplinary scientific representation
**Contribution:** Typed observations, units, calibration, uncertainty, and domain metadata in a shared system contract.  
**Components:** Mathematics, physics, chemistry, biology, and engineering metadata adapters; SI unit registry; observation/evidence traceability; covariance-aware first-order uncertainty propagation; nonlinear safeguards.  
**Status:** Implemented foundation.  
**Evidence:** `docs/ROADMAP.md` completed foundations.  
**Boundary:** Metadata adapters do not imply complete domain ontologies or validated cross-domain semantic mappings.  
**Next gate:** Domain-specific validators and held-out cross-domain mapping evaluations.  
**Novelty:** Not assessed.

### N-008 — Cross-disciplinary structural mapping
**Contribution:** Receiving-domain checks and structural mapping contracts for comparing representations across scientific domains.  
**Status:** Implemented foundation; mapping discovery remains incomplete.  
**Evidence:** `docs/ADVANCED_INTELLIGENCE_ROADMAP.md` W4.  
**Boundary:** Caller-supplied mappings and structural analogy do not establish shared mechanisms or causation.  
**Next gate:** Discover mappings and evaluate on held-out domains with domain-expert adjudication.  
**Novelty:** Not assessed.

### N-009 — Hypothesis generation and evaluation
**Contribution:** Bounded hypothesis templates and evidence-linked candidate evaluation with explicit proposed status.  
**Components:** Competing hypotheses; predictions; evidence links; falsification/counterexample records; human-reviewed disposition.  
**Status:** Implemented foundation; autonomous novelty and discovery performance unproven.  
**Evidence:** `docs/ADVANCED_INTELLIGENCE_ROADMAP.md` hypothesis-evaluation workstream; repository source/tests.  
**Boundary:** Generated hypotheses are candidates, not findings.  
**Next gate:** Preregistered falsification, evidence acquisition, calibrated comparison, and blind evaluation.  
**Novelty:** Not assessed.

### N-010 — Causal investigation screening
**Contribution:** Initial causal-model and ledger checks intended to screen causal investigations.  
**Status:** Implemented screening foundation.  
**Evidence:** `docs/ADVANCED_INTELLIGENCE_ROADMAP.md` causal-investigation workstream.  
**Boundary:** Screening is not causal identification; confounding, selection, measurement, and intervention assumptions require explicit treatment.  
**Next gate:** Add identification algorithms, confounding analysis, and intervention evidence with domain review.  
**Novelty:** Not assessed.

### N-011 — Autonomous research orchestration
**Contribution:** Campaign APIs and fail-closed review gates for coordinating research tasks.  
**Status:** Implemented orchestration foundation; planners/runners and closed-loop performance are incomplete.  
**Evidence:** `docs/ADVANCED_INTELLIGENCE_ROADMAP.md` autonomous-coordination workstream.  
**Boundary:** Injected runners and contracts are not a fully autonomous research agent.  
**Next gate:** Planner, tool adapters, resource policy, safe execution, and blinded closed-loop evaluation.  
**Novelty:** Not assessed.

### N-012 — BURA-Ω bounded-to-open research
**Contribution:** Supports expanding research questions/frontiers while keeping each execution finite, budgeted, and auditable.  
**Components:** Seed/frontier tracking; cycle budgets; finite execution limits; prioritization and research queues.  
**Status:** Implemented planning/orchestration foundation; open-ended scientific performance unvalidated.  
**Evidence:** Repository BURA-Ω and advanced-intelligence roadmap documentation.  
**Boundary:** Open research scope does not mean unlimited compute or guaranteed discovery.  
**Next gate:** Demonstrate safe frontier expansion, bounded scheduling, and useful outcomes on reproducible benchmark campaigns.  
**Novelty:** Not assessed.

### N-013 — Autonomous Laboratory Research (ALR)
**Contribution:** Architecture for linking hypotheses, experiment specifications, simulated execution, authorization, and retained evidence.  
**Components:** Experiment/protocol records; sample/instrument/measurement declarations; deterministic simulated adapter; execution records; human/external authorization contracts.  
**Status:** Simulation and authorization foundation; physical laboratory integration not established.  
**Evidence:** Repository laboratory/research orchestration documentation and source contracts.  
**Boundary:** No claim of operational instrument/robotics control without a concrete adapter, hardware tests, safety case, and authorized deployment.  
**Next gate:** Validate simulation fidelity, then separately qualify one instrument adapter under human supervision and safety controls.  
**Novelty:** Not assessed.

### N-014 — Reproducible computational research
**Contribution:** Versioned experiment records, configuration/digest retention, audit-chain validation, and deterministic replay for bounded workflows.  
**Status:** Implemented for the documented bounded integer workflow.  
**Evidence:** `docs/ROADMAP.md` completed foundations.  
**Boundary:** Replay reproduces declared computation, not the correctness of model assumptions, input data, or interpretation.  
**Next gate:** Extend only to workflows with explicit execution contracts and reproducibility boundaries.  
**Novelty:** Not assessed.

### N-015 — Bounded deterministic optimization vertical slice
**Contribution:** End-to-end bounded integer workflow across registration, representation, method selection, candidate generation, checks, and artifact persistence.  
**Status:** Implemented foundation with deterministic replay.  
**Evidence:** `docs/ROADMAP.md`.  
**Boundary:** This is not a general optimization solver or evidence of superiority over established solvers.  
**Next gate:** Add larger backends only with solver provenance, deterministic configuration, and independent result checking.  
**Novelty:** Not assessed.

### N-016 — Formal verification integration
**Contribution:** Lean-based checking and assurance records linked to narrowly encoded propositions and repository evidence.  
**Components:** Pinned toolchain; proof/check artifacts; theorem metadata; axiom/import recording; proof digests; prerequisite auditing; theorem-to-claim correspondence review.  
**Status:** Implemented assurance foundation; theorem synthesis and semantic fidelity remain human-dependent.  
**Evidence:** `docs/ADVANCED_INTELLIGENCE_ROADMAP.md` formal-verification workstream; relevant Lean workflows and PRs.  
**Boundary:** Lean compilation proves only the encoded proposition under its imports/axioms. It does not establish that the encoding matches the intended scientific claim.  
**Next gate:** Independently review statement fidelity and proof dependencies for each accepted formal claim.  
**Novelty:** Not assessed.

### N-017 — Millennium-problem research scaffolding
**Contribution:** Campaign and proof-obligation tracking for RH, P vs NP, Navier–Stokes, Yang–Mills, Hodge, and BSD research.  
**Status:** Research scaffolding; no theorem solution established by this register.  
**Evidence:** Campaign records and repository research documentation.  
**Boundary:** Research activity, passing software checks, or bounded model results do not solve any Millennium Prize Problem.  
**Next gate:** Require theorem-level statements, complete proofs, independent reproduction, human expert review, and accepted dossiers.  
**Novelty:** Not assessed.

### N-018 — Rust/Lean differential verification
**Contribution:** Cross-language comparison of executable Rust behavior and Lean-side representations/checks over shared adversarial corpora.  
**Components:** Shared JSON corpus; parser/record contract cases; DIMACS bounds; malformed/duplicate/unknown fields; sequence preservation; CI integration.  
**Status:** Active implementation; exact PR/head CI and theorem scope must be checked for each increment.  
**Evidence:** PR #1122 (merged per prior repository review); PR #1124 (merged per prior repository review); current repository history should be rechecked before release claims.  
**Boundary:** Differential agreement on a corpus is not a proof of all-input parser refinement or DRAT soundness.  
**Next gate:** Expand corpus provenance, prove the relevant refinement theorem, and independently reproduce clean-checkout results.  
**Novelty:** Not assessed.

### N-019 — DRAT/DIMACS verification assurance
**Contribution:** Adversarial parser and checker-boundary validation for DRAT/DIMACS artifacts.  
**Components:** Typed records; variable/literal bounds; line and integer boundaries; malformed JSON; Add/Delete semantics fixtures; independent reference checks.  
**Status:** Incremental implementation and verification; do not infer complete checker soundness.  
**Evidence:** Related Rust/Lean differential-corpus work, including PR #1122.  
**Boundary:** Test coverage and differential fixtures are not a universal soundness proof.  
**Next gate:** Formalize parser semantics and checker soundness against the precise DIMACS/DRAT specification.  
**Novelty:** Not assessed.

### N-020 — TECT / TECT-X epistemic governance
**Contribution:** Explicit governance of claim/evidence state transitions, separating AI-generated candidates from accepted knowledge.  
**Components:** Approval-bound transitions; typed states; decision records; canonical digests; exact retry/idempotency; changed-binding rejection; self-approval rejection; concurrency handling.  
**Status:** Implemented/in-progress across repository components; end-to-end governance acceptance must be assessed by exact PR and evidence.  
**Evidence:** ResearchOS/TECT roadmap and transition implementation history.  
**Boundary:** A transition receipt proves a recorded policy action, not the truth of a scientific claim.  
**Next gate:** End-to-end adversarial tests, authorized reviewer identity, policy version binding, and external reproduction.  
**Novelty:** Not assessed.

### N-021 — Research event and evidence registries
**Contribution:** Append-oriented research events and campaign evidence records with integrity checks and explicit state.  
**Components:** ResearchEventStore; CampaignEvidenceRegistry; hash-chain validation; evidence-state and contradiction preservation.  
**Status:** Implemented foundation / active integration.  
**Boundary:** Append-only application behavior and hash chains do not independently guarantee immutable storage or trusted identity.  
**Next gate:** Threat-model storage/admin compromise, verify authorization, and test recovery/rollback behavior.  
**Novelty:** Not assessed.

### N-022 — Autonomous engineering repair and assurance
**Contribution:** Structured workflow for repository inspection, exact failure diagnosis, targeted repair, regression testing, adversarial verification, and evidence-backed acceptance.  
**Components:** Repository/PR/CI inspection; root-cause records; repair hypotheses; minimal fixes; test evidence; exact-head status; no unsupported success claims.  
**Status:** Active engineering direction; individual agent/controller PRs require their own implementation and CI evidence.  
**Evidence:** Current agent/controller PRs and ResearchOS engineering methodology.  
**Boundary:** An agent contract or passing workflow does not prove autonomous repair reliability across arbitrary repositories.  
**Next gate:** Benchmark seeded failures, false-fix rate, regression rate, reproduction success, and human-review outcomes.  
**Novelty:** Not assessed.

### N-023 — Artifact integrity and verification receipts
**Contribution:** Byte-level artifact verification with explicit expected/actual digest results and path safety constraints.  
**Components:** SHA-256; path traversal rejection; symlink escape rejection; digest comparison; machine-readable receipts.  
**Status:** Incremental implementation; PR #1133 was cited in the preceding inventory and must be checked against live state before claiming merged/green.  
**Boundary:** Digest equality establishes byte equality, not origin identity, signature validity, immutability, or scientific correctness.  
**Next gate:** Verify exact PR state and test coverage; bind receipts to trusted producer identity and policy where required.  
**Novelty:** Not assessed.

### N-024 — Signed provenance and key governance
**Contribution:** Cryptographic attestations and key-policy controls for reproduction/evidence provenance.  
**Components:** Ed25519 attestations; key scope/time/revocation policies; witness-key registry; checkpoints/anti-rollback; worker receipts and host-governed key lifecycle.  
**Status:** Multiple incremental components implemented or in progress; maturity differs by component.  
**Evidence:** Relevant W27 and worker-receipt PR history; exact current PR/commit/check status must be recorded per component.  
**Boundary:** A valid signature establishes that a key signed bytes; trust depends on key custody, identity binding, policy, revocation, and context.  
**Next gate:** End-to-end adversarial lifecycle tests, revocation races, rollback tests, and independent review.  
**Novelty:** Not assessed.

### N-025 — Autonomous worker dispatch and execution receipts
**Contribution:** Host-governed worker dispatch with authenticated execution receipts and key lifecycle controls.  
**Status:** Incrementally implemented; full operational assurance remains dependent on transaction, rollback, trust, and recovery tests.  
**Evidence:** W8/W25–W27 worker and receipt PR history.  
**Boundary:** Receipt authentication does not establish that a worker's computation was scientifically correct.  
**Next gate:** Complete transaction rollback, checkpoint recovery, key revocation, and adversarial host/worker tests.  
**Novelty:** Not assessed.

### N-026 — Multi-campaign research coordination
**Contribution:** Shared campaign structures for parallel investigations with independent challenge, evidence, and theorem-level acceptance criteria.  
**Status:** Campaign framework and artifacts exist; independent reproductions/formal proofs/human reviews must be counted from actual accepted records.  
**Evidence:** Six-campaign research records and campaign tooling.  
**Boundary:** Campaign completion or CI success does not imply theorem resolution.  
**Next gate:** Per-campaign accepted dossiers with independently reproduced evidence and expert review.  
**Novelty:** Not assessed.

### N-027 — Counterexample- and contradiction-driven research
**Contribution:** Retains contradictions, counterexamples, missing evidence, and uncertainty as first-class research records that can trigger revalidation.  
**Status:** Implemented foundations across TIC/evidence/governance; end-to-end adaptive behavior requires evaluation.  
**Evidence:** TIC, evidence registry, TECT and campaign documentation.  
**Boundary:** Recording a counterexample does not guarantee the system correctly generalizes or updates a hypothesis.  
**Next gate:** Measure detection, classification, revalidation, and false-positive/false-negative rates on blinded challenge sets.  
**Novelty:** Not assessed.

### N-028 — Research curriculum and capability reporting
**Contribution:** Cumulative, evidence-linked engineering/research learning artifacts and explicit implementation/validation roadmaps.  
**Status:** Documented and incrementally maintained.  
**Evidence:** `docs/ADVANCED_INTELLIGENCE_ROADMAP.md` and cumulative engineering curriculum.  
**Boundary:** Documentation is not implementation evidence; status must remain tied to exact commits, tests, artifacts, and review.  
**Next gate:** Automate source-linked status extraction and stale-evidence detection.  
**Novelty:** Not assessed.

### N-029 — University and institutional adoption framework
**Contribution:** Potential educational, research-group, and institutional adoption materials derived from the architecture.  
**Status:** Documentation/productization direction; not a validated institutional deployment.  
**Evidence:** Existing curriculum, capability and adoption documentation where present.  
**Boundary:** Do not claim university adoption, institutional validation, or production deployment without signed evidence.  
**Next gate:** Pilot protocol, evaluation rubric, partner approval, and documented outcomes.  
**Novelty:** Not assessed.

### N-030 — Integrated assurance lifecycle
**Contribution:** Cross-layer integration of scientific intelligence, bounded execution, formal/software verification, provenance, and governed knowledge transitions.  
**Status:** Architectural thesis assembled from partial implementations; end-to-end integration and independent validation remain incomplete.  
**Evidence:** Architecture and advanced-intelligence roadmaps plus the component evidence above.  
**Boundary:** Integration is not itself proof of a novel scientific method or superior discovery performance.  
**Next gate:** Publish an end-to-end reference campaign with traceable inputs, exact software revisions, independent reproduction, reviewer decisions, and explicit limitations.  
**Novelty:** Not assessed.

## 4. Capability coverage index

The following list consolidates the capability inventory into traceable groups. Individual entries should be promoted to separate novelty claims only when a distinct technical contribution and evidence package can be articulated.

| ID range | Capability group | Included capabilities |
|---|---|---|
| C-001–C-012 | Core architecture | IMIA Ω; TGA-Ω; TIC; TECT; TECT-X; UMDG; TOPOS; MMRE; ADE; FVIE; RSMI; BURA-Ω |
| C-013–C-026 | Topological analysis | Target-relative gap detection; missing/unexpected nodes and edges; constraint mismatch; GSI; weighted priority; evidence/contradiction/uncertainty coverage; dependency impact; review-gated plans; finite complexes; GF(2) Betti numbers; persistent homology; Rips filtrations; metric/dimension/resource controls; diagram comparison |
| C-027–C-036 | Topological uncertainty and evaluation | Essential-class matching; perturbation summaries; coordinate-error bounds; bootstrap under declared assumptions; weight sensitivity; held-out priority evaluation; benchmark harness; raw repetition preservation; environment/revision/seed provenance; GUDHI/reference comparisons |
| C-037–C-050 | Scientific representation | Mathematics/physics/chemistry/biology/engineering adapters; typed observations; SI units; calibration; evidence traceability; first-order uncertainty; covariance-aware propagation; nonlinear safeguards; system fingerprints; domain mapping contracts |
| C-051–C-064 | Knowledge graph and evidence | Typed nodes/edges; source/evidence/claim/model/experiment/verification/result; traversal; bounded paths; claim trace; audit import; support/contradiction; finding schema; evidence binding; claim/hypothesis relations; reviewer-decision preservation; provenance digest; explicit authenticity/truth separation |
| C-065–C-076 | Hypothesis and causal research | Bounded templates; competing hypotheses; predictions; falsification; counterexamples; contradiction-aware assessment; evidence/experiment linkage; hypothesis refinement; human disposition; causal screening; confounding analysis direction; intervention evidence direction |
| C-077–C-090 | Laboratory and research execution | Experiment specifications; protocol records; sample/instrument declarations; measurement specifications; experiment ranking; simulated adapter; synthetic-measurement labels; execution records; authorization contracts; expiry checks; external adapter architecture; evidence retention; resource limits; human approval |
| C-091–C-104 | Reproducible computation and BURA | Versioned experiments; configuration/digest retention; hash-linked audit; deterministic replay; budget records; replay comparison; bounded integer optimization pipeline; research-frontier records; cycle budgets; prioritization; finite execution; open-scope/finite-compute separation |
| C-105–C-120 | Formal and mathematical assurance | Lean integration; pinned toolchain; proof/check artifacts; theorem metadata; axiom/import recording; proof digests; prerequisite auditing; theorem-to-claim binding; statement-fidelity review; six problem campaign scaffolds; proof obligations; explicit no-solution-claim boundary |
| C-121–C-140 | Rust/Lean and DRAT assurance | Rust-first verification; shared adversarial corpus; typed JSON contracts; duplicate/unknown/malformed-field cases; DIMACS bounds; literal/source-line boundaries; integer overflow; ordered literal preservation; Add/Delete semantics; independent fixtures; CI and clean-checkout reproduction |
| C-141–C-158 | TECT and research governance | Candidate/accepted distinction; transition control; approval receipts; canonical digests; explicit decisions; self-approval rejection; idempotency; changed-binding rejection; concurrency; event store; evidence registry; hash-chain checks; fail-closed adapters; contradiction/missing evidence/uncertainty; revalidation; human approval |
| C-159–C-178 | Provenance and security | Artifact hashes; signed attestations; key scope/time/revocation; witness-key registry; checkpoint/anti-rollback; authenticated worker receipts; host-governed dispatch; transaction rollback; path traversal/symlink defenses; exact byte verification; trust and identity boundaries |
| C-179–C-192 | Research campaigns and autonomous engineering | Six-campaign coordination; multiple research routes; theorem bridge obligations; challenge dossiers; adversarial testing; independent reproduction; root-cause analysis; repair hypotheses; targeted repair; regression tests; exact-head CI; persistent engineering lessons |
| C-193–C-204 | Advanced research and institutional use | Multidisciplinary orchestration; method selection; structural analogy; cross-domain hypothesis transfer; negative-knowledge retention; novelty/coherence assessment; adaptive prioritization; research-state persistence; curriculum; reproducibility instruction; institutional pilot framework; evidence-based capability reporting |

**Index interpretation:** C-001–C-204 are capability identifiers, not 204 independent novelty claims. Their implementation status is inherited from the relevant N-001–N-030 cluster and must be verified before being presented externally.

## 5. Evidence and acceptance schema

Every future novelty claim must be backed by a record containing:

| Field | Requirement |
|---|---|
| Novelty ID | Stable N-### identifier |
| Capability IDs | Relevant C-### identifiers |
| Claim | One falsifiable, technically precise statement |
| Difference from prior art | Specific mechanism/workflow/guarantee, not a broad adjective |
| Source paths | Exact repository paths and symbols |
| PR and commit | Exact merged PR and commit SHA, or open PR/head SHA |
| Implementation | NOT STARTED / IN PROGRESS / IMPLEMENTED |
| Validation | NOT RUN / UNIT-TESTED / INDEPENDENTLY CROSS-CHECKED / BLINDLY EVALUATED / INDEPENDENTLY REPRODUCED |
| Test evidence | Exact command, workflow/run, result, and artifact |
| Scope | Input domain, assumptions, supported configurations |
| Limitations | Known unsupported cases and unverified assumptions |
| Prior art | Search date, sources, closest references, claim-by-claim comparison |
| Reviewer | Named accountable reviewer or UNKNOWN |
| Disposition | PROPOSED / SUPPORTED-IN-SCOPE / CONTRADICTED-IN-SCOPE / VERIFIED-IN-SCOPE / BLOCKED |
| Next gate | One measurable acceptance criterion |

No evidence field may be filled with an inferred value. Use UNKNOWN when the repository or artifact does not establish it.

## 6. Prior-art and intellectual-property review protocol

Before using “novel,” “first,” “unique,” “patentable,” or equivalent language in a publication or commercial claim:

1. Define the narrow technical claim and its required elements.
2. Search scholarly literature, patents, standards, and open-source implementations.
3. Identify the closest references and their publication/priority dates.
4. Build an element-by-element comparison, distinguishing known components from the proposed combination.
5. Record differences that are technically substantive and enabled by the implementation.
6. Have qualified patent counsel assess patentability, inventorship, ownership, disclosure timing, and freedom to operate.
7. Keep scientific validation separate from legal novelty and patentability.

This register is not a legal opinion and does not establish ownership, inventorship, patent eligibility, novelty, non-obviousness, or freedom to operate.

## 7. Priority roadmap

| Priority | Work item | Acceptance gate |
|---|---|---|
| P0 | Source-map all N-001–N-030 clusters | Each cluster has exact paths, symbols, PRs, commits, and tests or explicit UNKNOWN |
| P0 | Verify current PR/CI states cited in this register | Exact live state; no reliance on stale summaries |
| P1 | Complete TIC benchmark and scale evidence | Versioned Linux/Windows artifacts, paired measurements, independent correctness checks |
| P1 | Complete uncertainty calibration | Known-truth and blinded held-out coverage evaluation |
| P1 | End-to-end evidence/claim/governance integration | Adversarial tests preserve provenance, contradiction, and approval boundaries |
| P1 | Rust/Lean semantic assurance | Statement correspondence and independent clean-checkout reproduction |
| P2 | ALR supervised pilot | One instrument adapter, safety review, authorization, reproducible evidence |
| P2 | Autonomous repair benchmark | Seeded failures, baseline comparison, false-fix/regression/reproduction metrics |
| P2 | Prior-art dossier | Element-level literature/patent comparison for selected claims |
| P3 | External research/institutional pilot | Approved protocol, independent evaluator, documented results |

## 8. Release and reporting rules

- A merged PR proves merge state, not scientific validity.
- A passing unit test proves only the tested behavior under the tested conditions.
- Differential testing supports agreement on the tested corpus, not all-input equivalence.
- A Lean proof establishes the encoded theorem under its imports and axioms; statement fidelity is a separate obligation.
- A digest establishes byte integrity relative to the digest; identity and truth require separate evidence.
- A signature establishes signing by a key; trust requires key and identity governance.
- A replay establishes reproducibility of the declared computation, not correctness of the model or interpretation.
- A campaign is not complete without its explicit acceptance evidence.
- No theorem may be marked solved without a complete proof, independent reproduction, and expert review.
- Never advertise proposed capabilities as deployed or independently validated.

## 9. Maintenance

Update this register in the same PR that adds a materially new capability or changes its acceptance status. Every update must include exact source/PR/commit evidence, validation scope, limitations, and the next gate. Review the register for stale references at each release.

**Initial disposition:** Architecture and capability inventory recorded. Prior-art novelty: NOT ASSESSED. End-to-end scientific validation: NOT ESTABLISHED.

## 10. Evidence mapping automation

The first local evidence-mapping utility is implemented in `scripts/map_novelty_evidence.py`; its behavior and limits are documented in `docs/NOVELTY_EVIDENCE_MAPPER.md`, with regression tests in `tests/test_novelty_evidence_mapper.py`.

This utility performs repository path-presence checks and extracts explicit PR references from each novelty cluster's first Evidence line. It does not establish implementation completeness, query GitHub/CI, validate test outcomes, or assess scientific validity or prior-art novelty. Its output therefore leaves implementation, CI, scientific-validity, and prior-art dispositions explicitly unassessed.

**Next gate:** add exact-commit-bound GitHub metadata collection and tests for stale, unavailable, failing, and successful CI evidence. Do not promote any novelty or implementation claim based on path presence alone.

## 11. Novelty claim coverage audit

The structural claim-coverage audit is implemented in `scripts/audit_novelty_claim_coverage.py`, documented in `docs/NOVELTY_CLAIM_COVERAGE_AUDIT.md`, and covered by `tests/test_novelty_claim_coverage.py`. It combines the local path mapper and exact-SHA GitHub evidence collector outputs to flag missing source citations, unresolved cited paths, absent PR references, unavailable metadata, missing commit bindings, and pending/failed/unavailable checks.

A `STRUCTURALLY_MAPPED` result means only that the supplied records contain no detected structural gap. It is not a semantic source-to-claim review and does not establish implementation correctness, scientific validity, prior-art novelty, or patentability. Missing citations are evidence gaps, not proof that code is absent. All claim-level dispositions remain unchanged pending human review.

**Next gate:** generate the audit from a clean checkout and current GitHub evidence, inspect every flagged cluster, and have a reviewer confirm source-to-claim correspondence before any status promotion.
