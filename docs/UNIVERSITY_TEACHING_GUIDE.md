# IMIA Ω University Teaching and Research Onboarding Guide

**Audience:** faculty, students, research software engineers, libraries, and university research offices.

> **Scope:** This is an educational guide, not a claim of institutional production readiness. Use public, synthetic, or specifically approved data. Confirm current functionality in the README, source, tests, and release notes.

## 1. Learning outcomes

Learners should be able to:
1. Convert a broad topic into a bounded, falsifiable research question.
2. Identify entities, variables, relationships, units, constraints, and assumptions.
3. Distinguish observations, model outputs, hypotheses, evidence, and conclusions.
4. Select a method appropriate to the mathematical and empirical structure.
5. Run a documented computational workflow and preserve its artifacts.
6. Test edge cases and counterexamples.
7. Explain what a successful test does and does not establish.
8. Report uncertainty, provenance, limitations, and reproduction status.
9. Distinguish formal proof checking from empirical validation.
10. Propose a defensible next experiment.

## 2. Course formats

| Format | Duration | Deliverable |
|---|---:|---|
| Introductory seminar | 60–90 minutes | Research-state map |
| Practical workshop | Half day | Reproducible computational experiment |
| Short course | 2–4 weeks | Auditable mini-project |
| Undergraduate module | 4–6 weeks | Question, model, experiment, report |
| Graduate methods module | 6–10 weeks | Competing hypotheses and validation dossier |
| Research-group pilot | 4–8 weeks | Baseline comparison and adoption recommendation |

Start with one bounded problem class and non-sensitive data.

## 3. Ninety-minute introductory session

1. **10 min — Research question:** distinguish topic, question, hypothesis, and claim.
2. **10 min — Representation:** identify entities, variables, relationships, units, and constraints.
3. **15 min — Gap analysis:** compare observed and target states; identify missing links.
4. **15 min — Method selection:** compare exact, numerical, symbolic, statistical, and experimental routes.
5. **15 min — Execution:** run one documented computational example.
6. **10 min — Verification:** inspect outputs, rerun, test a boundary case, and seek a counterexample.
7. **10 min — Evidence:** identify artifacts, provenance, uncertainty, and what remains unproved.
8. **5 min — Reflection:** state one justified conclusion and one next question.

## 4. Six-week teaching sequence

### Week 1 — Research questions and scientific states
Topics: observation, question, claim, hypothesis, model, evidence, conclusion.
Exercise: rewrite a broad topic as one falsifiable question with explicit scope and failure conditions.
Deliverable: research question and operational definitions.

### Week 2 — Systems representation and topological gaps
Topics: entities, edges, state variables, dependencies, constraints, target states.
Exercise: draw a system graph and identify at least three missing or uncertain relationships.
Deliverable: annotated system map and gap register.

### Week 3 — Mathematical methods and computational experiments
Topics: exact arithmetic, numerical approximation, optimization, simulation, statistics, complexity, resource budgets.
Exercise: choose a method and justify its assumptions; compare with one alternative.
Deliverable: method-selection note and reproducible run.

### Week 4 — Evidence, counterexamples, and verification
Topics: test oracles, independent checks, proof obligations, falsification, reproducibility, provenance.
Exercise: introduce an invalid or adversarial case and document the response.
Deliverable: test report and evidence bundle.

### Week 5 — Multidisciplinary translation
Topics: domain adapters, units, measurement models, domain-specific validation, ethics.
Exercise: represent the same abstract workflow in two disciplines and identify assumptions that cannot be shared.
Deliverable: domain mapping and validation checklist.

### Week 6 — Research report and peer review
Topics: methods reporting, baselines, limitations, independent reproduction, governance.
Exercise: submit an auditable report and conduct structured peer review.
Deliverable: final report and review record.

## 5. Instructor guidance

- Require students to state the question and assumptions before running tools.
- Assess reasoning and verification, not generated-text volume.
- Require at least one failure analysis or counterexample.
- Distinguish source retrieval from claim validation.
- Label generated suggestions, executed computations, human decisions, and verified claims separately.
- Do not award proof credit for a numerical pattern without a valid proof.
- Do not treat repeated model agreement as independent evidence.
- Provide equivalent non-AI routes for core learning outcomes.
- Follow institutional rules for disclosure, accessibility, academic integrity, and data handling.

## 6. Assessment rubric

| Criterion | Weight | Strong performance |
|---|---:|---|
| Question and scope | 10% | Precise, falsifiable, appropriately bounded |
| Representation | 15% | Correct entities, relationships, units, constraints |
| Method selection | 15% | Justified against assumptions and alternatives |
| Execution record | 10% | Exact version, inputs, configuration, outputs |
| Verification | 20% | Independent checks, edge cases, counterexamples |
| Evidence and provenance | 10% | Sources and artifacts traceable |
| Limitations and uncertainty | 10% | Explicit and calibrated |
| Communication | 10% | Understandable and reproducible |

This is a teaching aid, not a validated grading instrument.

## 7. Student research-report template

1. Research question and scope
2. Definitions, assumptions, and exclusions
3. Background literature and source-quality assessment
4. System representation and target state
5. Candidate hypotheses and competing explanations
6. Method selection and rationale
7. Data and artifact provenance
8. Environment, software version, and configuration
9. Execution protocol and results
10. Verification, counterexamples, and baselines
11. Uncertainty, limitations, and deviations
12. Conclusion with exact claim scope
13. Reproduction instructions
14. Next falsifiable question

## 8. Research-group pilot protocol

1. Select one workflow and non-sensitive data.
2. Document the existing baseline process.
3. Define primary and secondary measures before the pilot.
4. Record participant roles, training, and support needs.
5. Run matched tasks through both workflows.
6. Have an independent reviewer assess a sample where feasible.
7. Record failures, workarounds, and missing capabilities.
8. Compare correctness, evidence completeness, time, effort, and reproducibility.
9. Document security, privacy, and operational gaps.
10. Decide whether to stop, revise, extend, or seek deployment review.

A pilot supports conclusions only under its observed conditions.

## 9. Discussion questions

1. What makes a research question falsifiable?
2. How can a correct computation answer the wrong question?
3. What does a hash establish, and what does it not establish?
4. When does a test provide evidence, and when does it constitute a proof?
5. What makes a reproduction independent?
6. How should inconclusive results be reported?
7. Which assumptions must remain domain-specific?
8. What should happen when an agent recommends an unauthorized action?
9. What evidence would justify expanding a pilot?

**Teaching principle:** make reasoning inspectable; do not teach deference to a tool.
