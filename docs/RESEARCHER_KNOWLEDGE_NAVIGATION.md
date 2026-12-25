# Researcher Knowledge Navigation System

**Status:** curated, machine-readable learning and resource index.  
**Catalog:** [research_knowledge_map.json](research_knowledge_map.json)  
**Audience:** researchers, faculty, students, research software engineers, and interdisciplinary teams.

## Purpose

This layer connects the existing IMIA educational resources into navigable learning pathways. It provides:

- prerequisite relationships between research competencies;
- cross-disciplinary method-selection guidance;
- four audience-oriented learning sequences;
- links from each concept to relevant repository resources; and
- validation rules for catalog integrity.

The catalog is a curated index, not an automatically inferred ontology, competency certification, recommendation engine, or claim-evaluation mechanism. Prerequisite edges express a suggested order and can be challenged or revised.

## Start with a pathway

| Pathway | Intended audience | Typical effort | Primary output |
|---|---|---:|---|
| New researcher | Undergraduate, new graduate student, or new team member | 2–4 weeks | Scoped question through calibrated report |
| Mathematics | Mathematicians and formal-methods researchers | 3–6 weeks | Statement, assumptions, proof routes, and review status |
| Empirical science | Laboratory, field, clinical, engineering, and environmental teams | 4–8 weeks | Protocol, measurement register, uncertainty plan, and review |
| Research software | Research software engineers and computational labs | 2–5 weeks | Reproducible software experiment and bounded claims |

The JSON catalog contains the ordered concept IDs and resource IDs for each pathway. Use it as the canonical source when building future UI, CLI, or course integrations.

## Method selection guide

Choose methods from the structure of the question, not from tool availability:

| Route | Best suited to | Essential boundary |
|---|---|---|
| Deductive proof / formal verification | Precisely stated propositions | Checker success does not establish statement fidelity or sound assumptions |
| Exact symbolic / algebraic | Exact identities and algebraic structure | Exact computation is not automatically a general theorem |
| Analytic | Limits, convergence, inequalities, differential equations | State regularity, boundary, and convergence assumptions |
| Combinatorial / structural | Finite configurations, graphs, invariants | Finite enumeration does not prove unrestricted claims |
| Probabilistic / statistical | Sampling, uncertainty, stochastic systems | State estimand, design, dependence, and uncertainty |
| Numerical / simulation | Approximate solutions and model behavior | Report conditioning, stability, convergence, and error |
| Optimization / search | Declared objectives and feasible sets | Optimality is scoped to the encoded model and termination evidence |
| Empirical / laboratory | Claims requiring real-world observations | Requires domain protocol, controls, calibrated measurement, and ethics/safety review |
| Causal inference | Intervention effects and counterfactuals | Association and prediction alone do not identify causal effects |
| Hybrid | Multi-part questions needing complementary evidence | Preserve each subclaim's assumptions and acceptance criteria |

A defensible research plan often compares exact, analytic, structural, computational, probabilistic, numerical, and empirical routes rather than prematurely forcing one approach.

## Core navigation model

The catalog organizes competencies across this progression:

1. **Frame:** question, scope, definitions, and assumptions.
2. **Represent:** entities, relationships, measurements, units, and provenance.
3. **Analyze:** topology, gaps, constraints, and method selection.
4. **Investigate:** proof routes, computation, statistics, experiments, and competing hypotheses.
5. **Challenge:** counterexamples, adversarial tests, sensitivity, and alternative explanations.
6. **Verify:** proof obligations, reproducibility, independent review, and evidence synthesis.
7. **Govern:** human review, ethics, safety, privacy, and calibrated conclusions.

Concept prerequisites are a suggested learning graph, not a rigid linear curriculum. A researcher may revisit earlier concepts when evidence reveals a missing assumption or an inadequate representation.

## Use the navigator from the CLI

After installing the project (for example, `pip install -e .`), use the `imia research` commands:

```bash
# Search competency topics; optionally filter by exact catalog domain
imia research topics "formal proof"
imia research topics "uncertainty" --domain empirical_science

# Inspect available pathways or one pathway with its resolved resources
imia research pathways
imia research pathway mathematics

# Build a prerequisite-aware learning plan for a target competency
imia research plan verification_proof

# Rank method descriptions by transparent keyword overlap
imia research methods "statistical sampling and uncertainty" --limit 5
```

The topic search and method ranking are lexical retrieval over curated catalog text, not semantic search or expert judgment. Method rankings expose matched terms, scores, and limitations so researchers can review the basis. The plan command returns the transitive prerequisite closure in topological order. It does not record learner progress or certify competence.

## Catalog structure and integrity

`research_knowledge_map.json` is the canonical data artifact. It includes:

- `resources`: repository-relative documents and their roles;
- `concepts`: stable IDs, domains, levels, prerequisite IDs, and resource links;
- `methods`: use conditions, prerequisites, and explicit limits;
- `pathways`: audience, effort estimate, ordered concepts, resources, and deliverables;
- `navigation_rules`: interpretation and assurance boundaries.

Run the focused integrity tests from the repository root:

```bash
pytest tests/test_research_navigation_catalog.py
```

The tests check JSON validity, unique IDs, referential integrity, acyclic prerequisite relationships, pathway references, and existence of linked resources. They do not evaluate the pedagogical quality of the recommendations or certify learner competence.

## Extending the catalog

When adding a concept or pathway:

1. Assign a stable, unique ID.
2. State the domain and learning level.
3. Add only prerequisites that materially support the concept.
4. Link to existing, relevant repository resources.
5. Keep method assumptions and limits explicit.
6. Add or update a pathway with an audience and tangible deliverable.
7. Run the focused tests and review the resulting learning order with domain experts.

Do not infer scientific truth, causality, proof validity, or claim acceptance from catalog membership or pathway completion.
