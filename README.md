# IMIA Ω — Integrated Multidisciplinary Intelligence Architecture

IMIA Ω is an evidence-aware software architecture for representing scientific systems, identifying structural gaps, generating testable hypotheses, and tracking verification across disciplines.

**Release scope:** executable reference implementation (v0.1.0). This is not a general scientific-intelligence system and does not automatically establish scientific truth.

## IMIA Ω Research Application

A Streamlit interface over the existing research engine is available in `app.py`.
It includes command center, TGA/TIC gap analysis, BURA-Ω frontier assessment,
simulated ALR experiments, Millennium research tracks, and read-only ResearchOS/TECT
assurance snapshot inspection.

```bash
pip install -e ".[app]"
streamlit run app.py
```

See [docs/RESEARCH_APPLICATION.md](docs/RESEARCH_APPLICATION.md) for scope,
safety boundaries, and deployment limitations.


## Repository-wide capability architecture

IMIA is developed as a **governed multidisciplinary research and intelligence
architecture**. Its components connect scientific representation, structural
analysis, mathematical computation, experiment planning, formal verification,
evidence provenance, and controlled execution. Component maturity varies:
implemented foundations, bounded reference implementations, research
prototypes, and planned integrations are distinguished rather than presented
as one fully autonomous system.

### Integrated capability domains

| Domain | Repository capabilities | Current boundary |
|---|---|---|
| Scientific representation | Versioned scientific-system contracts; domain metadata adapters; typed observations; evidence and calibration references; uncertainty-aware records | Validates declared structure and assumptions, not scientific truth |
| Knowledge and evidence graph | Typed source, evidence, claim, model, experiment, verification, and result nodes; provenance relationships; claim tracing and dependency analysis | Relationships are caller-supplied; graph edges do not prove causality or truth |
| TGA-Ω / TIC / TOPOS | Target-relative gap analysis; recursive TGA decomposition; gap records and severity indicators; finite homology; persistent-homology reference algorithms; persistence comparison and sensitivity summaries | Reference algorithms and descriptive scores; no universal cross-domain calibration or autonomous causal discovery |
| Mathematical reasoning (UMRE-Ω) | Bounded integer optimization; exact finite-box polynomial search; rational symbolic polynomial operations; finite counterexample search; differential reference tests | Exactness is limited to supported encodings and declared finite domains; not an unrestricted solver |
| Research expansion (BURA-Ω) | Bounded validated foundations with an expandable research frontier and finite execution budgets | Frontier selection plans work; it does not itself execute research or establish claims |
| Autonomous laboratory research (ALR-Ω) | Experiment specifications; competing-hypothesis ranking; information-gain selection; deterministic synthetic simulation; runtime and evidence assurance | Physical instruments and robotics require separately supplied, authorized adapters; simulated readings are not observations |
| World models | Numeric predictive evaluation; optional JEPA-inspired latent predictor; multi-seed WMC orchestration; interpretable state-transition and simulation models | Research baselines, not validated physical understanding, causal identification, or general planning |
| Formal mathematics | Lean 4 / Mathlib build and evidence adapters; theorem metadata; declaration export; axiom/dependency audits; theorem-to-claim traceability; proof-obligation registries | Kernel checking applies to encoded statements and assumptions; human statement-fidelity review and independent reproduction remain essential |
| ResearchOS / TECT-X | Evidence lifecycle, claim-state governance, contradiction/counterexample/missing-evidence records, dependency revalidation, review gates, and acceptance controls | A recorded status is only as trustworthy as its underlying evidence and authenticated provenance |
| Universal Eventuality Engineering | Canonical event registry, coverage audits, event taxonomies, assurance dimensions, and developing execution/recovery scenarios | Registry presence or taxonomy coverage does not prove a working handler or complete runtime coverage |
| Agentic engineering | Rust-first engineering controller; commit-bound evidence; task event logs; model-backed repair planning; host-governed patch scope and sandbox execution development | Model output is a proposal; host policy controls execution; exact-head tests, independent validation, and human approval remain separate gates |

### How the architecture fits together

The intended research lifecycle is:

**Represent → Analyze → Identify gaps → Form competing hypotheses → Select
methods or experiments → Execute within policy → Capture evidence → Verify
independently → Govern claim state → Revalidate affected dependencies.**

The software-engineering lifecycle follows the same governance principle:

**Inspect exact source state → Diagnose with evidence → Propose a constrained
repair → Apply under host authorization → Test in an isolated environment →
Independently challenge and reproduce → Request human acceptance.**

These are composable architectural pathways, not a claim that every transition
is currently automated end to end.

### Distinctive architectural contributions

IMIA's principal novelty hypothesis is the integration of several concerns that
are often implemented separately:

1. **Epistemic governance as an execution control.** Proposed outputs remain
   distinct from reviewed, supported, reproduced, rejected, and inconclusive
   claims; consequential transitions require their own evidence gates.
2. **Structural gap analysis as research navigation.** TGA-Ω/TIC organize
   target-relative structural, constraint, evidence, and uncertainty gaps into
   reviewable follow-up work rather than treating a single score as discovery.
3. **Open-ended research with finite execution.** BURA-Ω permits the research
   frontier to expand while individual cycles remain budgeted and governed.
4. **Cross-domain representation with explicit semantic limits.** Domain
   adapters and typed mappings preserve assumptions and receiving-domain
   validation requirements; structural similarity alone is not treated as
   causal or scientific equivalence.
5. **Research-to-evidence traceability.** Experiments, computational outputs,
   formal artifacts, claims, and reviews can be linked through explicit records
   and dependency relationships.
6. **Independent verification as a separate stage.** Test success, formal
   checking, independent reproduction, human review, and acceptance are
   different evidence categories, not interchangeable labels.
7. **Shared eventuality and recovery governance.** The canonical event
   vocabulary provides a common framework for detection, classification,
   handling, persistence, governance, and verification across research and
   engineering workflows.

These are architectural contributions and hypotheses for comparative
evaluation—not claims of proven scientific novelty, universal intelligence, or
superior performance. Novelty and effectiveness require comparison against
relevant baselines, independent review, and reproducible results.

### Assurance and maturity policy

- **Implemented** means code or a documented interface exists; it does not
  imply independent validation.
- **Unit-tested** means the specified tests passed; it does not establish
  correctness outside their tested cases.
- **Independently cross-checked** requires a meaningfully separate reference
  implementation or method.
- **Independently reproduced** requires a separately provisioned reproduction
  with retained inputs, environment, outputs, and provenance.
- **Accepted** requires the applicable TECT-X evidence gates and any required
  human authorization.

A green CI run does not prove a scientific claim. A Lean build verifies the
encoded proposition relative to its kernel, axioms, and imported libraries; it
does not by itself prove that the formal statement faithfully represents the
intended theorem. A content digest supports integrity checking, not source
authenticity. No Millennium Prize problem is claimed as solved by this
repository.

### Capability roadmap and evidence

The detailed, evidence-qualified workstreams and acceptance gates are maintained
in [docs/ADVANCED_INTELLIGENCE_ROADMAP.md](docs/ADVANCED_INTELLIGENCE_ROADMAP.md).
The architecture and assurance boundaries are further described in
[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md),
[docs/SCIENTIFIC_KNOWLEDGE_GRAPH.md](docs/SCIENTIFIC_KNOWLEDGE_GRAPH.md),
[docs/VERIFICATION_POLICY.md](docs/VERIFICATION_POLICY.md),
[docs/AUTONOMOUS_LABORATORY_RESEARCH.md](docs/AUTONOMOUS_LABORATORY_RESEARCH.md),
and [tools/imia-engineering-agent/README.md](tools/imia-engineering-agent/README.md).

The registered novelty hypotheses, prior-art boundaries, comparative evaluation protocols,
reviewer-independence policy, and TECT-X novelty-state gates are maintained in
[docs/IMIA_NOVELTY_DOSSIER.md](docs/IMIA_NOVELTY_DOSSIER.md).

## Pipeline

Observe → Represent → Validate → Analyze → Generate hypotheses → Verify → Preserve

The foundation includes versioned scientific-system contracts, graph topology, observed-versus-target gap analysis, bounded hypothesis templates, evidence-gated claim states, JSON reports, and a CLI.

Five domain metadata adapters cover mathematics, physics, chemistry, biology, and engineering. Typed observations capture measured quantities, timestamps, methods, evidence references, and optional standard uncertainty. Traceability checks connect observations, calibration records, and claims to registered evidence IDs. Uncertainty support includes first-order independent-component and covariance-aware propagation with explicit nonlinear-model safeguards. These features check structure and declared assumptions, not scientific support.

## IMIA 1.0 bounded end-to-end workflow

**Register problem → represent structure (TOPOS/UMDG) → select method (MMRE) → generate candidate (ADE) → independently recheck (FVIE) → preserve run artifact (RSMI).**

~~~bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
imia demo
imia validate examples/biology_observed.json
imia analyze examples/biology_observed.json examples/biology_target.json --out report.json
imia solve examples/bounded_integer_optimization.json --out run-artifact.json
pytest
~~~

The integrated workflow currently supports finite bounded integer variables and linear integer objectives/constraints, using exhaustive enumeration with a configurable state budget. See docs/END_TO_END_WORKFLOW.md for its contract, rationale, and limitations.

## BURA-Ω — Bounded-to-Unbounded Research Architecture

BURA-Ω establishes a validated bounded foundation while allowing the research frontier to expand beyond the initial seed problem. **Unbounded means open-ended research scope, not infinite computation.** Every execution cycle remains finite and subject to explicit cost/task budgets and the existing operational approval controls.

The reference API is available in `imia.bura`:

~~~python
from imia.bura import (
    BURAPlan, BoundedFoundation, ResearchFrontierItem,
    add_frontier_item, assess_frontier,
)

foundation = BoundedFoundation(
    foundation_id="seed-001",
    domain="mathematics",
    seed_problem="declared bounded research problem",
    scope_statement="explicit finite seed scope",
    validation_state="BOUNDED_VALIDATED",
)
plan = BURAPlan(foundation=foundation, cycle_budget=10, cycle_limit=5)
plan = add_frontier_item(plan, ResearchFrontierItem(
    item_id="frontier-001",
    question="Does the observed structure extend to a broader class?",
    scope="broader mathematical class",
    relation_to_seed="EXTENDS_SEED",
    rationale="candidate follow-up requiring independent evaluation",
    estimated_cost=3,
))
cycle = assess_frontier(plan)
~~~

Selection creates a finite cycle plan only; it does not execute research or promote claims. See [docs/BURA_OMEGA.md](docs/BURA_OMEGA.md). BURA composes with the open-research policy, adaptive research queue and injected open-ended orchestrator rather than bypassing them.

## IMIA-ALR Ω — Autonomous Laboratory Research

The first ALR milestone adds a hardware-independent experiment specification,
competing-hypothesis experiment ranking, a deterministic simulation adapter,
and a fail-closed authorization contract for optional external physical-lab
adapters. Simulated measurements are explicitly marked synthetic and are never
reported as observed measurements. No physical instrument or robotics adapter
is bundled. See [docs/AUTONOMOUS_LABORATORY_RESEARCH.md](docs/AUTONOMOUS_LABORATORY_RESEARCH.md)
and [tests/test_alr.py](tests/test_alr.py).

```python
from imia.alr import build_experiment_spec, SimulatedLabAdapter, execute_experiment

spec = build_experiment_spec(
    experiment_id="pilot-001",
    title="Response comparison",
    objective="Compare candidate response models.",
    sample_ids=["sample-001"],
    instruments=["simulated-spectrometer"],
    protocol=[{"step": 1, "action": "equilibrate"}],
    measurements=[{"name": "response", "unit": "arbitrary_unit"}],
)
record = execute_experiment(spec, SimulatedLabAdapter())
assert record["adapter_result"]["synthetic"] is True
```

Physical execution is unavailable without a separately supplied adapter,
approved safety review, matching unexpired human authorization, and adapter-
level hardware safeguards. The authorization object is not identity
authentication or proof of institutional approval.

## Reproducible computational experiments

Create a versioned experiment record and replay it:

~~~python
from imia.experiment import create_experiment_record, replay_experiment

record = create_experiment_record(problem, max_states=100_000)
replay = replay_experiment(record)
assert replay["valid"] and replay["reproduced"]
~~~

Replay validates retained record/artifact digests and the hash-linked event sequence, then re-executes the bounded integer workflow using the recorded state budget. It does not execute arbitrary code or reproduce external/laboratory experiments. See docs/COMPUTATIONAL_EXPERIMENTS.md.

## Unbounded mathematical research cycle

The three-track cycle coordinates unrestricted mathematical routes, Rust/Lean verification engineering, and ResearchOS evidence governance across all six Millennium campaigns. It includes at least two distinct routes per problem, explicit theorem-level bridge obligations, falsification strategies, seven deliverables, and finite execution budgets that do not restrict mathematical scope. Generate a non-executing plan with `imia.millennium_cycle.research_cycle_plan(...)`. See [docs/UNBOUNDED_MATHEMATICAL_RESEARCH_CYCLE.md](docs/UNBOUNDED_MATHEMATICAL_RESEARCH_CYCLE.md).

## Millennium research program

IMIA includes a structured research registry for the six non-Poincaré Millennium Prize Problems. It organizes proof obligations, bounded computational support, formal-verification boundaries, and non-certifying research plans; it does not claim to solve any of the problems.

See [docs/MILLENNIUM_RESEARCH_PROGRAM.md](docs/MILLENNIUM_RESEARCH_PROGRAM.md), [docs/SIX_PROBLEM_RESEARCH_ORCHESTRATOR.md](docs/SIX_PROBLEM_RESEARCH_ORCHESTRATOR.md), and [formal/README.md](formal/README.md).

~~~python
from imia.millennium import list_problems, research_plan

for problem in list_problems():
    print(problem.id, problem.title)

plan = research_plan("riemann-hypothesis")
~~~

Persistent research workspaces and dashboards are available:

~~~bash
python -m imia.millennium_workspace list
python -m imia.millennium_workspace init riemann-hypothesis
python -m imia.millennium_workspace dashboard
~~~

## Architecture and implementation docs

- docs/RESEARCHER_UNIVERSITY_MATHEMATICS_FAQ.md — broad Q&A guide for researchers, universities, faculty, students, mathematics, scientific disciplines, reproducibility, AI agents, security, and adoption.
- docs/UNIVERSITY_TEACHING_GUIDE.md — course formats, six-week teaching sequence, instructor guidance, assessment rubric, report template, and research-group pilot.
- docs/MATHEMATICS_RESEARCH_CURRICULUM.md — twelve mathematics/formal-reasoning modules, method-selection matrix, proof-obligation ledger, counterexample protocol, and capstone projects.
- docs/MULTIDISCIPLINARY_DOMAIN_HANDBOOK.md — domain-specific metadata and validation guidance for mathematics, physics, chemistry, biology, medicine, engineering, environment, agriculture, and social science.
- docs/HANDS_ON_TUTORIALS_AND_VERIFICATION.md — installation, validation, gap analysis, bounded optimization, experiment replay, counterexamples, evidence states, and proof-review tutorials.
- docs/INSTITUTIONAL_ADOPTION_GUIDE.md — staged pilot, evaluation metrics, security/privacy review, governance, procurement questions, and go/revise/stop criteria.
- docs/ARCHITECTURE.md
- docs/SCIENTIFIC_STATE_MODEL.md
- docs/VERIFICATION_POLICY.md
- docs/EVIDENCE_AND_UNITS.md
- docs/OBSERVATIONS_AND_TRACEABILITY.md
- docs/UNCERTAINTY_AND_CALIBRATION.md
- docs/DOMAIN_ADAPTERS.md
- docs/END_TO_END_WORKFLOW.md
- docs/COMPUTATIONAL_EXPERIMENTS.md
- docs/BURA_OMEGA.md
- docs/ROADMAP.md
- docs/ADVANCED_INTELLIGENCE_ROADMAP.md — capability status, sequenced workstreams, acceptance gates, and required progress reporting.
- docs/TIC_BENCHMARKS.md
- docs/MILLENNIUM_RESEARCH_PROGRAM.md
- formal/README.md

## Scientific limitations

The target system must be supplied explicitly. The v1 gap score is a transparent heuristic, not a universal scientific distance and is not calibrated across disciplines. Graph relationships do not establish causality. Generated hypotheses are proposals, not findings. A SHA-256 digest supports content-integrity checking but does not establish authenticity or truth. Domain adapters preserve discipline-specific metadata boundaries but do not establish scientific validity.

The scientific knowledge graph records caller-declared source, evidence, claim, experiment, model, verification, and result relationships; it does not infer or prove them. See docs/SCIENTIFIC_KNOWLEDGE_GRAPH.md. The bounded optimizer is exact only for the declared finite integer search space and encoded linear model. It is not a general-purpose solver. Experiment replay establishes reproducibility only for the bounded deterministic computation and retained configuration; it does not validate the scientific model, data, or interpretation. Included datasets are synthetic software demonstrations only. Do not use demo output for clinical, safety-critical, engineering, financial, or policy decisions.

## Development

~~~
ruff check .
pytest
python -m unittest discover -s tests -p "test_workflow.py" -v
python -m unittest discover -s tests -p "test_experiment_replay.py" -v
~~~

Contributions require tests, provenance for external data, documented assumptions, and limitations. See CONTRIBUTING.md.

## Lean formal verification pilot

A pinned Lean 4 / Mathlib project and formal-check evidence adapter are available.
The pilot compiles two elementary identities and records theorem metadata,
imports, declared axioms, toolchain versions, compiler result, and artifact hash.
A successful build is not automatic acceptance of a mathematical claim; statement
fidelity and axiom review remain required. See
[docs/LEAN_FORMAL_VERIFICATION_ADAPTER.md](docs/LEAN_FORMAL_VERIFICATION_ADAPTER.md).

## Formal proof evidence integration

Lean formal-check records can now be linked to claims in the proof dependency
registry. The registry preserves proof artifact hashes, compiler outcomes, and
provenance while keeping claim-state promotion separate. See
[docs/FORMAL_CHECK_PROOF_REGISTRY_INTEGRATION.md](docs/FORMAL_CHECK_PROOF_REGISTRY_INTEGRATION.md).

## Theorem-to-claim traceability

A human-reviewed traceability layer links Lean declarations to registered IMIA claims. Approval requires a passed formal check and an exact statement match after whitespace folding; it records reviewer, rationale, assumptions, and artifact hash without promoting the claim. This conservative check is not semantic equivalence. See [docs/THEOREM_CLAIM_TRACEABILITY.md](docs/THEOREM_CLAIM_TRACEABILITY.md).

## Theorem prerequisite and assumption audit

IMIA can audit researcher-declared theorem prerequisites against registered assumptions and the dependency graph. It flags missing or inactive assumptions, missing edges, unsupported prerequisite claims, dependency cycles, failed formal checks, and missing approved theorem-to-claim traceability. The report is non-mutating and does not establish mathematical necessity or proof validity. See [docs/THEOREM_PREREQUISITE_AUDIT.md](docs/THEOREM_PREREQUISITE_AUDIT.md).

### Millennium proof-registry integration

The six Millennium workspaces can register obligations as proposed proof-registry claims, synchronize formal-check references, and run the existing non-mutating prerequisite audit. See [docs/MILLENNIUM_PROOF_REGISTRY_INTEGRATION.md](docs/MILLENNIUM_PROOF_REGISTRY_INTEGRATION.md). These operations do not promote claims or certify a solution.

### Millennium problem-specific formalization scaffolds

IMIA now provides a structured draft package for each of the six Millennium tracks. Each package identifies core mathematical objects, preserves the registered open-problem target, and explicitly marks definitions as not formalized pending source review. No Lean declarations or proofs are generated by this scaffold. See [docs/MILLENNIUM_FORMALIZATION_ENGINE.md](docs/MILLENNIUM_FORMALIZATION_ENGINE.md).

~~~
python -m imia.millennium_formalization list
python -m imia.millennium_formalization show riemann-hypothesis
~~~

## Topological Intelligence Core (TIC)

The additive TIC layer extends the existing target-relative gap analysis with
stable gap records, a configurable 0-100 Gap Severity Index, explicit evidence
and uncertainty coverage, dependency-impact inputs, and a non-executing
gap-resolution plan. It provides finite simplicial homology diagnostics (Betti numbers over GF(2))
persistent homology, and deterministic Vietoris-Rips filtration construction
with full-dimensional mode and configurable resource guards, using reference
boundary-matrix algorithms. TIC also compares persistence diagrams with an
exact bottleneck metric and explicit essential-class and uncertainty handling.

The existing `imia analyze` workflow now includes `topological_intelligence`
and `gap_resolution_plan` in its JSON report while preserving the original
`gap_analysis` and hypothesis output.

See [docs/TOPOLOGICAL_INTELLIGENCE_CORE.md](docs/TOPOLOGICAL_INTELLIGENCE_CORE.md)
and [docs/TIC_BENCHMARKS.md](docs/TIC_BENCHMARKS.md).

TIC's GSI weights are provisional and not calibrated across disciplines.
Unknown evidence and uncertainty are reported explicitly. Plans do not execute
experiments, promote claims, establish causality, authenticate sources, or
validate experimental truth. Optimized large-scale persistence backends, causal inference, autonomous research execution and general-purpose
theorem proving remain future work.

Persistence-diagram sensitivity can be summarized across caller-generated
perturbation reports, optionally tracking observed-to-target discrepancy.
These summaries are empirical for the supplied perturbation ensemble, not
statistical confidence intervals or universal stability guarantees. See
`analyze_persistence_stability` in the TIC documentation.

## Recursive Topological Gap Intelligence (TGA-Ω∞)

The additive `imia.tga_omega` module compares caller-supplied current and target
system graphs, reports structural/constraint/evidence-status gaps and descriptive
graph invariants, and recursively decomposes explicitly supplied subgaps under
depth and node budgets. It does not infer child gaps, causality, semantic
equivalence, scientific validity, or proof. ResearchOS/TECT claim promotion is
explicitly not authorized by structural analysis alone. See
[docs/TGA_OMEGA_INFINITY.md](docs/TGA_OMEGA_INFINITY.md).


## UMRE-Ω — Mathematical Reasoning Expansion

The additive `imia.polynomial` backend extends the original linear bounded-integer workflow to exact integer-coefficient multivariate polynomial objectives and equality/inequality constraints over explicitly finite integer boxes. It supports arbitrary finite polynomial degree, exact integer evaluation, exhaustive search under a state budget, and a separate full-domain re-enumeration pass. It also provides finite-box counterexample search for universal polynomial claims; no-counterexample results remain explicitly non-proving and cannot promote claims.

~~~python
from imia.polynomial import solve_polynomial_problem, search_polynomial_conjecture

result = solve_polynomial_problem(problem, max_states=100_000)
search = search_polynomial_conjecture(conjecture, max_states=100_000)
~~~

See [docs/UMRE_OMEGA.md](docs/UMRE_OMEGA.md). This is not an unrestricted nonlinear solver: continuous variables, unbounded domains, transcendental expressions, arbitrary nonlinear programming, and general theorem proving remain unsupported. General Diophantine solvability is undecidable. Exactness applies only to the encoded finite integer domain.


### UMRE exact rational symbolic polynomial layer

The additive `imia.symbolic_polynomial` module implements canonical multivariate polynomial normalization over the rationals, exact addition and multiplication, symbolic differentiation, exact rational evaluation, and canonical polynomial equality. Coefficients use integer-backed fractions; floating-point coefficients are rejected. This layer does not yet provide rational functions, equation solving, Gröbner bases, an independent CAS oracle, or Lean proof certificates. See [docs/UMRE_RATIONAL_SYMBOLIC.md](docs/UMRE_RATIONAL_SYMBOLIC.md).


### UMRE independent symbolic differential validation

The symbolic polynomial test suite now includes a separately implemented sparse
rational-polynomial oracle and fixed-seed differential comparisons. This is
independent test code, not an external CAS or formal proof. See
[docs/UMRE_SYMBOLIC_ORACLE.md](docs/UMRE_SYMBOLIC_ORACLE.md).

## LeCun World Model Challenge (WMC)

The additive WMC research module translates published world-model arguments into six falsifiable campaigns. The initial executable evaluator compares declared numeric next-state features against observed outcomes with explicit tolerances and descriptive aggregation. It does not train JEPA, infer causality, plan, or establish physical understanding. Research protocol and limits: [docs/WORLD_MODEL_CHALLENGE.md](docs/WORLD_MODEL_CHALLENGE.md). Run [tests/test_world_model_challenge.py](tests/test_world_model_challenge.py).


## Optional JEPA-inspired world-model baseline

An initial trainable latent predictor is available as an optional PyTorch extra. It uses an online encoder, stop-gradient EMA target encoder, and action-conditioned predictor, with zero-action ablation and a ResearchOS evidence-record adapter. This is a research baseline inspired by JEPA, not a full JEPA implementation and not a validated physical world model. See [docs/JEPA_INSPIRED_WORLD_MODEL.md](docs/JEPA_INSPIRED_WORLD_MODEL.md). Install with `pip install -e ".[world-model]"` and run `pytest tests/test_jepa_world_model.py`. Held-out latent alignment is not causal, physical, planning, or scientific validation.


## Six-campaign World Model Challenge orchestration

The optional WMC orchestrator runs the current predictive baselines for WMC-01 and WMC-02 across multiple seeds, records validation/test metrics and action ablations, and emits per-seed model artifacts plus protocol/dataset digests. WMC-03 through WMC-06 remain explicitly blocked until their distinct causal, planning, continual-learning, and scientific-discovery protocols are implemented. See [docs/WMC_ORCHESTRATOR.md](docs/WMC_ORCHESTRATOR.md). Install with `pip install -e ".[world-model]"`.


## Researcher and university knowledge resources

The following guides support education, research planning, mathematical investigation, multidisciplinary work, and institutional evaluation. They are guidance documents; they do not imply that every described workflow is implemented in the software.

- [Interactive Research Navigator](src/imia/research_navigator.py) — catalog-backed topic search, pathway inspection, prerequisite plans, and transparent method ranking (`imia research`).
- [Research Navigator Tests](tests/test_research_navigator.py) — focused behavior and CLI tests.
- [Researcher Knowledge Navigation System](docs/RESEARCHER_KNOWLEDGE_NAVIGATION.md) — prerequisite graph, method-selection routes, audience pathways, and catalog integrity tests.
- [Machine-readable Research Knowledge Map](docs/research_knowledge_map.json) — versioned concepts, prerequisites, methods, pathways, and resource links.
- [525-Question Research Bank](docs/RESEARCH_QUESTION_BANK_500.md) — 21 research domains, 25 questions and answers per domain, covering research design, measurements, methods, assumptions, uncertainty, validation, reproducibility, causal claims, AI use, governance, and reporting.
- [Researcher, University, Mathematics and Scientific Computing FAQ](docs/RESEARCHER_UNIVERSITY_MATHEMATICS_FAQ.md) — IMIA orientation and common questions.
- [University Teaching Guide](docs/UNIVERSITY_TEACHING_GUIDE.md) — course formats, lesson plans, assessment, and student research reports.
- [Mathematics Research Curriculum](docs/MATHEMATICS_RESEARCH_CURRICULUM.md) — mathematical methods, proof obligations, formal reasoning, and counterexamples.
- [Multidisciplinary Domain Handbook](docs/MULTIDISCIPLINARY_DOMAIN_HANDBOOK.md) — domain-specific metadata and validation.
- [Hands-on Tutorials and Verification](docs/HANDS_ON_TUTORIALS_AND_VERIFICATION.md) — documented commands, bounded computation, replay, and evidence boundaries.
- [Institutional Pilot and Adoption Guide](docs/INSTITUTIONAL_ADOPTION_GUIDE.md) — staged evaluation, governance, security, and adoption criteria.


## Persistent researcher workspaces

The local workspace layer records structured research-question intake, researcher-declared learning progress, project links to curated pathways, and references to project evidence. Records are versioned JSON with atomic file replacement. Progress is not competence certification, and evidence links begin unassessed; no claim is automatically promoted.

See [docs/PERSISTENT_RESEARCHER_WORKSPACES.md](docs/PERSISTENT_RESEARCHER_WORKSPACES.md) and `tests/test_research_workspace.py`.

```bash
imia workspace init research-workspace.json
imia workspace question add research-workspace.json --title "Research question" --question "What is being investigated?" --domain mathematics --scope "Declared domain" --desired-output "Proof or counterexample"
imia workspace progress set research-workspace.json question_formulation completed
imia workspace project add research-workspace.json --title "Investigation" --pathway mathematics
imia workspace evidence research-workspace.json PROJECT_ID --label "Candidate source" --uri "https://example.org/source" --kind paper
```


### Workspace evidence and claim registry integration

Workspace evidence references can be explicitly registered as typed IMIA `EvidenceRecord` objects and linked to an existing `ProofRegistry` claim. The adapter preserves the claim's current status and leaves evidence assessment unassessed; it does not promote claims or authenticate sources.

See [docs/RESEARCH_WORKSPACE_REGISTRY_BRIDGE.md](docs/RESEARCH_WORKSPACE_REGISTRY_BRIDGE.md).

```bash
imia workspace link-evidence research-workspace.json PROJECT_ID EVIDENCE_ID \
  --claim-id CLAIM_ID --claim-registry proof-registry.json \
  --evidence-registry workspace-evidence-registry.json
```


## Research paper and submission materials

A submission-development package for the IMIA Ω research architecture paper is maintained in [research/paper](research/paper/README.md). It includes the LaTeX manuscript, contribution/evidence matrix, TikZ architecture figures, comparative evaluation protocol, and supplementary-material release structure. The package is a manuscript draft and evaluation plan; it does not claim completed empirical validation or solutions to the six open mathematical problems.


## PEA-Ω — Psychometric Epistemic Assurance

The additive PEA-Ω adapter measures declared structural, connectivity,
constraint, evidence, and descriptive-invariant gaps in complete recursive
TGA-Ω∞ reports. It also computes descriptive Brier/ECE calibration metrics
from supplied adjudicated outcomes and Fleiss' kappa from multi-rater matrices.
Dynamic and causal gaps remain explicitly unassessed where TGA v1 does not
supply those measurements. PEA records bind to the source TGA report digest
and cannot promote claims or authorize TECT-X transitions.

Run TGA first, then measure the report:

```bash
imia tga examples/pea_omega/research_gap.json --out tga-report.json
python -m imia.pea_omega tga-report.json --measurement-id study-001 --calibration-cases examples/pea_omega/calibration_cases.json --ratings examples/pea_omega/evaluator_ratings.json --out pea-report.json --evidence-out pea-evidence.json --evidence-id pea-study-001 --source-id IMIA:TGA:research-assurance --locator tga-report.json --collected-at 2026-12-26T00:00:00+00:00 --reviewer reviewer-001
pytest tests/test_pea_omega.py
```

The Python module is the executable statistical reference. A std-only Rust
crate provides typed contract and non-promotion invariants; cross-language
serialization and statistical differential conformance remain future work.
See [docs/PEA_OMEGA.md](docs/PEA_OMEGA.md).

## IMIA-ALR Ω Runtime Assurance

The runtime-assurance layer adds static adapter-interface conformance checks, calibration-linked measurement provenance, sensor freshness/limit/interlock evaluation, and guarded execution-state transitions with a hash-linked event ledger. These are software checks only: they do not authenticate instruments or operators, certify calibration, establish measurement accuracy, or replace hardware interlocks. No physical instrument driver or emergency-stop circuit is included. See [docs/ALR_RUNTIME_ASSURANCE.md](docs/ALR_RUNTIME_ASSURANCE.md) and [tests/test_alr_assurance.py](tests/test_alr_assurance.py).

## IMIA-ALR Ω Closed-Loop Simulation

The next ALR layer provides a deterministic synthetic instrument simulator, feedback-guided candidate ranking, bounded closed-loop simulation, anomaly-triggered suspension, replay, and an evidence gate for human review. All generated readings are synthetic; this does not connect to physical laboratory equipment or establish scientific conclusions. See [docs/ALR_CLOSED_LOOP_SIMULATION.md](docs/ALR_CLOSED_LOOP_SIMULATION.md) and [tests/test_alr_closed_loop.py](tests/test_alr_closed_loop.py).

## IMIA-ALR Ω Evidence Assurance

The evidence layer packages simulation runs with a content digest, validates experiment/sample bindings and the execution ledger, and runs deterministic adversarial mutation checks. It validates software artifacts only; it does not authenticate sources, prove scientific truth, or certify physical evidence. See [docs/ALR_EVIDENCE_ASSURANCE.md](docs/ALR_EVIDENCE_ASSURANCE.md) and [tests/test_alr_evidence.py](tests/test_alr_evidence.py).


## General-purpose theorem proving (GTP)

IMIA now has an initial universal theorem representation contract with explicit
scope, quantified variables, definitions, assumptions, dependencies, and proof
obligations. The contract registers proposed theorem claims into the existing
ProofRegistry without promoting them. This is the GTP-01 foundation, not yet an
AI theorem prover or automatic Lean formalizer. See
[docs/GENERAL_PURPOSE_THEOREM_PROVING.md](docs/GENERAL_PURPOSE_THEOREM_PROVING.md)
and [docs/ROADMAP.md](docs/ROADMAP.md).

## IMIA-ALR Ω Rust Evidence Verification

A separately implemented Rust verifier and CLI re-check evidence bundle digests, synthetic-only execution, measurement/sample bindings, replay digests, execution-ledger transitions, and the no-claim-promotion gate. CI tests the Rust implementation and passes a Python-produced evidence bundle to the Rust CLI. This is cross-language implementation diversity, not proof of scientific truth, authenticated provenance, or physical reproducibility. See [docs/ALR_RUST_EVIDENCE_VERIFIER.md](docs/ALR_RUST_EVIDENCE_VERIFIER.md) and [tests/test_alr_rust_interop.py](tests/test_alr_rust_interop.py).


The Rust verifier is assessed against the six assurance dimensions (detection, classification, handling, persistence, governance, verification) used by Universal Eventuality Engineering. See [the ALR/UEE assurance crosswalk](docs/ALR_UEE_ASSURANCE_CROSSWALK.md). This is a control mapping, not a claim that a canonical eventuality taxonomy has been adopted.

## Scientific World-Model and Simulation Engine

The additive `imia.scientific_world_model` subsystem provides explicit affine state-transition models, same-dataset comparison of competing predictive models, model-conditional counterfactual action scenarios, and reproducible Monte Carlo simulation with declared process noise and between-model disagreement. It is separate from the optional JEPA-inspired latent predictor: this engine uses caller-declared interpretable equations and does not infer physical laws or causal effects. Predictive quantiles are conditional summaries, not calibrated confidence intervals. See [docs/SCIENTIFIC_WORLD_MODEL_ENGINE.md](docs/SCIENTIFIC_WORLD_MODEL_ENGINE.md) and [tests/test_scientific_world_model.py](tests/test_scientific_world_model.py).



## SAT Structural Engine Ω

The exploratory DIMACS descriptor baseline and the bounded exact-width/adversarial laboratory are documented in [docs/SAT_STRUCTURAL_ENGINE_OMEGA_V2.md](docs/SAT_STRUCTURAL_ENGINE_OMEGA_V2.md). The exact-width engine is exponential and reports exact values only when its bounded search completes; it is not a SAT solver or a P versus NP result.
