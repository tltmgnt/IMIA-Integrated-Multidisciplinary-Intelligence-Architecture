# IMIA Ω Researcher, University, Mathematics & Scientific Computing FAQ

**Audience:** researchers, faculty, students, research administrators, laboratory teams, mathematicians, engineers, scientific-software developers, reviewers, and public-sector research organizations.

**Purpose:** explain what IMIA is, what it can currently do, how to evaluate it, how to contribute, and what evidence is required before relying on its outputs.

**Status:** educational and project-orientation guide. It is not a claim that every capability described as a research direction is already implemented. Check the repository roadmap, release notes, tests, and exact artifacts for current implementation and validation status.

---

## 1. Understanding IMIA

### Q1. What is IMIA Ω?
**A.** IMIA (Integrated Multidisciplinary Intelligence Architecture) is an evidence-aware software architecture for representing scientific problems, identifying structural gaps, generating testable hypotheses, supporting computational investigation, and preserving verification evidence. Its purpose is to help organize research workflows—not to replace scientific judgment or automatically establish truth.

### Q2. What problem is IMIA intended to solve?
**A.** Research work is often fragmented across papers, datasets, code, models, experiments, assumptions, and review records. IMIA aims to connect these elements in a traceable workflow so that a researcher can inspect how a question was represented, which methods were selected, what was tested, what evidence was retained, and which conclusions remain uncertain.

### Q3. Is IMIA an AI chatbot?
**A.** No. A conversational interface may be one way to interact with an intelligent research system, but IMIA's central concern is the structured research lifecycle: problem representation, topology and gap analysis, hypothesis generation, experiment planning, evaluation, verification, provenance, and governed knowledge updates.

### Q4. Is IMIA a general artificial scientist?
**A.** No such unrestricted claim is made. The repository is an evolving reference implementation with bounded capabilities and explicitly documented limitations. General autonomous scientific discovery remains a research objective, not an established property.

### Q5. What does “multidisciplinary” mean?
**A.** It means that the architecture is designed to represent and connect problems across fields while preserving domain-specific assumptions, units, methods, evidence standards, and validation requirements. It does not mean that one generic model or score is valid in every discipline.

### Q6. What is the basic workflow?
**A.** A high-level workflow is: observe and register a problem → represent its structure → validate inputs and assumptions → analyze gaps → generate competing hypotheses → plan or perform permitted tests → evaluate evidence → verify claims → preserve results and provenance → revise the research state.

### Q7. What is the difference between IMIA and a literature-search tool?
**A.** Literature search retrieves and summarizes external material. IMIA is intended to organize a research process around explicit problem structures, hypotheses, methods, computational or experimental records, verification conditions, and retained evidence. Literature retrieval can inform IMIA, but citations alone do not validate a claim.

### Q8. What is the difference between IMIA and a numerical solver?
**A.** A solver addresses a defined mathematical problem under specified assumptions. IMIA can help represent the problem, record the chosen method, compare candidate results, and preserve verification evidence. It does not make an unsupported solver result correct.

### Q9. Who is the intended user?
**A.** Researchers, faculty, graduate and undergraduate students, research software engineers, laboratory teams, interdisciplinary centers, university research offices, and organizations that need traceable technical investigations.

### Q10. What is the current maturity?
**A.** Treat the repository as an evolving research software reference implementation. Read the README and roadmap for implemented scope, tests for software behavior, and acceptance gates for capabilities that remain incomplete. A merged pull request is not equivalent to independent scientific validation or production certification.

---

## 2. Questions from researchers and principal investigators

### Q11. How would a researcher start a project in IMIA?
**A.** Define a research question and its scope; identify the system, variables, entities, relationships, constraints, and target state; register available observations and evidence references; state assumptions and uncertainty; then choose an appropriate analysis or experiment workflow. Keep the initial problem narrow enough to evaluate, but record possible extensions separately.

### Q12. What should a good research question contain?
**A.** It should identify the phenomenon or system, the question being investigated, the domain and scope, relevant conditions, what is currently known, what evidence is available, what outcome would distinguish competing explanations, and what would count as a meaningful negative result.

### Q13. Can IMIA help formulate hypotheses?
**A.** It can support structured hypothesis generation and comparison. A generated hypothesis is a proposal. Researchers must assess novelty, plausibility, assumptions, testability, prior literature, and possible falsifiers before treating it as a serious candidate.

### Q14. Can IMIA decide which hypothesis is true?
**A.** Not by generation or ranking alone. A conclusion requires appropriate evidence and a justified evaluation procedure. Competing explanations should remain visible when the available evidence does not discriminate between them.

### Q15. How should negative results be handled?
**A.** Preserve them with the same care as positive results: the protocol, conditions, data or output references, analysis, uncertainty, deviations, and interpretation. A failed test may constrain a hypothesis, reveal a faulty method, or expose an incomplete model; it should not silently disappear.

### Q16. Can IMIA manage a research campaign?
**A.** The architecture includes research orchestration and campaign concepts. The actual degree of automation depends on implemented adapters, configured tools, execution permissions, and acceptance status. A planned action must not be represented as an executed experiment.

### Q17. Can it recommend the next experiment?
**A.** Active-learning and experiment-planning components can support recommendations based on declared models, priors, likelihoods, costs, risks, budgets, and information-gain criteria. Recommendations are conditional on those inputs. They do not authenticate assumptions, execute laboratory work, or establish that predicted outcomes will occur.

### Q18. Does IMIA replace a principal investigator?
**A.** No. The PI and research team remain responsible for research design, ethics, safety, domain interpretation, data stewardship, and publication decisions. IMIA should make assumptions and evidence easier to inspect, not transfer accountability to software.

### Q19. Can it help with peer review?
**A.** It can help organize claims, methods, evidence references, computational artifacts, limitations, and reproducibility questions for reviewers. It cannot replace expert peer review, editorial judgment, or field-specific standards.

### Q20. How should a team report an IMIA-assisted result?
**A.** Report the research question, scope, software version and commit, input-data provenance, method and configuration, environment, execution record, validation procedure, baselines, sample size, uncertainty, deviations, limitations, and independent review or reproduction status. Separate machine-generated suggestions from researcher decisions.

---

## 3. Questions from universities, faculty, and students

### Q21. How could a university use IMIA?
**A.** Potential uses include research-methods education, computational reproducibility exercises, interdisciplinary project organization, mathematical experimentation, laboratory workflow documentation, benchmark evaluation, and research-software engineering. Each use should begin with a scoped pilot and appropriate institutional review.

### Q22. Could IMIA support undergraduate teaching?
**A.** Yes, as a learning aid for structured inquiry. Students can practice defining questions, stating assumptions, comparing methods, testing examples and counterexamples, recording computational experiments, and explaining why evidence does or does not support a conclusion. Instructors should require students to verify outputs independently.

### Q23. Could it support graduate research?
**A.** It may help graduate students maintain explicit research states, competing hypotheses, experiment plans, computational records, and evidence links. It should complement—not replace—advisor supervision, literature review, disciplinary training, and formal research-integrity requirements.

### Q24. Could a university research office use it?
**A.** Potentially, for project-level traceability, milestone evidence, reproducibility documentation, and technical review packages. Institutional deployment would require access control, privacy and retention policies, security review, records-management alignment, and integration testing.

### Q25. Can it be used in a classroom without a laboratory?
**A.** Yes. Students can use mathematical examples, public datasets, synthetic teaching fixtures, and deterministic computational experiments. Synthetic examples are useful for software instruction but must not be presented as empirical evidence about the real world.

### Q26. How should faculty evaluate student work produced with AI?
**A.** Assess the student's problem formulation, assumptions, method choice, derivations, source quality, code, counterexamples, independent checks, interpretation, and ability to explain limitations. Require a clear record of AI assistance and prohibit unsupported claims of proof or experimental validation.

### Q27. Can IMIA help teach research ethics?
**A.** It can provide structured prompts and records for provenance, attribution, consent status, data restrictions, preregistration, conflicts of interest, and transparent reporting. Ethical approval and compliance determinations must come from the relevant human authorities and institutional processes.

### Q28. Is IMIA suitable for grading or admissions decisions?
**A.** The repository does not establish validity for high-stakes educational decisions. Do not use it to make or automate grading, admissions, hiring, or disciplinary decisions without a separately validated, institutionally approved process and appropriate safeguards.

### Q29. Can a university contribute a domain module?
**A.** Yes. A useful contribution defines the domain's entities, quantities, units, assumptions, data contracts, validation rules, supported methods, failure cases, example fixtures, and tests. It should preserve the distinction between syntactic validity and scientific validity.

### Q30. What would a responsible university pilot look like?
**A.** Select one course or research group, one bounded problem class, non-sensitive data, a named faculty lead, a baseline workflow, measurable evaluation criteria, and a review date. Compare time, traceability, error detection, reproducibility, and learning outcomes against the existing process. Do not infer broad institutional value from a single demonstration.

---

## 4. Mathematics and formal reasoning

### Q31. Can IMIA solve mathematical problems?
**A.** The repository includes bounded mathematical and computational workflows. For example, its documented bounded optimizer addresses finite bounded integer variables with linear objectives and constraints under an explicit state budget. This is exact only for the encoded finite search space; it is not a general-purpose solver.

### Q32. Does IMIA prove theorems?
**A.** Formal-verification integrations and proof-oriented workflows can help check a precisely stated proposition when a suitable proof and formalization are supplied. A proof assistant verifies a formal statement under its logic and axioms. That does not automatically establish that the formal statement accurately captures the intended informal theorem.

### Q33. What is the difference between a proof candidate and a verified proof?
**A.** A proof candidate is an attempted derivation or formal artifact. A verified proof is accepted by the relevant proof-checking system for the exact formal proposition and environment. The proposition, definitions, axioms, imported dependencies, and correspondence to the intended claim must also be reviewed.

### Q34. Can a numerical experiment prove a theorem?
**A.** Generally, no. Testing many cases can reveal patterns, falsify universal conjectures through a counterexample, or provide evidence for a conjecture. A finite set of successful examples does not prove an unrestricted universal statement unless a separate theorem justifies that inference.

### Q35. How does IMIA handle counterexamples?
**A.** Counterexamples should be preserved as first-class evidence, linked to the exact claim, assumptions, model, and execution that produced them. A valid counterexample can refute a universal claim over its stated domain; it may also reveal that the domain or assumptions were underspecified.

### Q36. Can it investigate open mathematical problems?
**A.** It can organize research questions, definitions, known results, subproblems, computational experiments, proof obligations, and candidate approaches. It must not claim to solve an open problem without a complete, independently scrutinized proof accepted by the mathematical community.

### Q37. What about the Millennium Prize Problems?
**A.** The repository contains a structured research program for the six non-Poincaré Millennium Prize Problems. This is an organizational and research-planning framework, not evidence that IMIA has solved any of them. Any proposed result requires rigorous proof, expert scrutiny, and compliance with the relevant prize requirements.

### Q38. Can IMIA work with symbolic mathematics?
**A.** Symbolic methods can be integrated for explicitly supported expressions and domains. Exactness depends on the representation, coefficient domain, algebraic assumptions, algorithm, and verification procedure. Floating-point equality must not be confused with exact symbolic identity.

### Q39. How should a mathematical claim be represented?
**A.** Record the exact proposition, definitions, domain, quantifiers, assumptions, dependencies, proof status, proof artifact or citation, checker and version, and known counterexamples. Distinguish conjecture, conditional result, computational evidence, formal proof, and independently reviewed theorem.

### Q40. Does a successful Lean or other proof-assistant build establish the whole research claim?
**A.** It establishes that the checked formal artifact is accepted by that toolchain for the encoded proposition and imported environment. It does not by itself establish semantic fidelity to the intended theorem, correctness of external data, novelty, or independent mathematical acceptance.

### Q41. Can IMIA compare competing mathematical approaches?
**A.** It can help organize assumptions, applicable domains, complexity, dependencies, proof obligations, computational behavior, counterexamples, and evidence for each approach. A comparison is meaningful only when the approaches address equivalent problems under clearly stated conditions.

### Q42. How should bounded and unbounded claims be distinguished?
**A.** State the exact finite domain, resource budget, and conditions for any bounded result. An open-ended research agenda may explore broader classes, but finite computation cannot silently be generalized to an unrestricted domain. Each extension requires a new argument or proof.

---

## 5. Scientific disciplines and domain-specific use

### Q43. Can IMIA support physics research?
**A.** Potentially, by representing physical systems, variables, units, governing equations, boundary conditions, measurements, uncertainty, and competing models. A physics workflow must validate dimensional consistency and domain assumptions; software structure alone does not validate a physical theory.

### Q44. Can it support chemistry?
**A.** A chemistry adapter could represent compounds, reactions, conditions, quantities, units, instruments, analytical methods, and uncertainty. Chemical safety, reaction validity, measurement calibration, and domain review remain essential.

### Q45. Can it support biology?
**A.** It can organize multiscale representations such as genome, epigenome, transcriptome, proteome, metabolome, networks, cells, tissues, and phenotypes. Relationships across these levels should be treated as hypotheses or declared mappings unless supported by appropriate evidence and causal analysis.

### Q46. Can it support medicine or clinical research?
**A.** It may support research documentation, evidence mapping, computational analysis, and reproducibility under approved conditions. It is not a clinical decision system by default. Protected health information, human-subjects research, clinical validation, regulatory requirements, and institutional approvals must be addressed before any relevant deployment.

### Q47. Can it support engineering?
**A.** It can help organize requirements, system topology, constraints, models, tests, failure modes, calibration, and verification evidence. Safety-critical engineering use requires domain-specific standards, independent validation, qualified review, and a documented hazard process.

### Q48. Can it support environmental or climate science?
**A.** It can represent observations, spatial and temporal scales, model assumptions, uncertainty, scenario definitions, and provenance. Researchers must address sampling bias, missingness, sensor calibration, model discrepancy, and the limits of extrapolation.

### Q49. Can it support economics or social science?
**A.** It can organize constructs, variables, datasets, identification assumptions, competing models, interventions, and uncertainty. Observational association is not automatically causal. Ethical, privacy, representativeness, and fairness considerations must be addressed.

### Q50. Can it support agriculture?
**A.** A farm-system representation can connect location, soil, weather, crop, season, farm practices, and constraints. Outputs should be decision-support research artifacts, not substitutes for farmers, agronomists, extension services, or locally appropriate expertise.

### Q51. Can it support interdisciplinary research?
**A.** Yes, if teams explicitly map concepts across domains and document where definitions differ. A shared label does not guarantee that two disciplines measure the same construct. Cross-domain mappings should be tested on examples and reviewed by domain experts.

### Q52. Can it compare evidence from different disciplines?
**A.** It can organize evidence and make assumptions visible, but evidence standards are discipline- and question-dependent. A laboratory measurement, proof, observational study, simulation, and expert judgment are not interchangeable evidence types.

---

## 6. Data, evidence, provenance, and scientific validity

### Q53. What counts as evidence in IMIA?
**A.** Evidence may include datasets, observations, measurements, calibration records, source documents, code, model outputs, proof artifacts, experiment records, review records, or reproducibility reports. Each item should have an identifier, provenance, relevant version, and a clear relationship to the claim it supports or challenges.

### Q54. Does a SHA-256 hash prove a dataset is authentic?
**A.** No. A hash can help detect whether bytes differ from a previously recorded digest. It does not establish who created the file, whether the source is trustworthy, whether the data were collected correctly, or whether the data support a scientific conclusion.

### Q55. Does a digital signature prove the signer is a named researcher?
**A.** No. A signature shows that the corresponding private key signed the specified bytes, assuming the cryptographic verification is correct. Identity, affiliation, role, key custody, and authorization require independently authenticated processes.

### Q56. What is provenance?
**A.** Provenance is the record of where an artifact came from and how it was produced or transformed: source, version, author or responsible process, timestamps and their trust status, tools, parameters, dependencies, transformations, and links to predecessor artifacts.

### Q57. What is reproducibility?
**A.** Reproducibility is the ability to obtain a consistent result by rerunning a documented procedure under sufficiently specified conditions. The exact definition varies by field. Re-executing code is not the same as independently reproducing a laboratory result or validating the underlying theory.

### Q58. What is independent reproduction?
**A.** It requires a meaningful degree of separation from the original result—such as a separate team, environment, data acquisition, implementation, or infrastructure—appropriate to the claim. The independence criteria must be declared; merely rerunning the same script in the same environment is not enough.

### Q59. What is uncertainty?
**A.** Uncertainty describes limitations in knowledge about quantities, models, measurements, sampling, or inference. It should be characterized using a justified method and assumptions. Unknown uncertainty must remain unknown rather than being replaced with an invented zero or confidence interval.

### Q60. Can a confidence interval prove a result is correct?
**A.** No. A confidence interval quantifies uncertainty under a statistical model and sampling assumptions. It does not fix biased data, invalid measurement, confounding, model misspecification, or an inappropriate analysis plan.

### Q61. How does IMIA treat synthetic data?
**A.** Synthetic fixtures are useful for deterministic tests, examples, and software validation. They do not establish empirical performance on real populations or physical systems. Reports must label synthetic data clearly.

### Q62. How should conflicting evidence be handled?
**A.** Preserve the conflicting records, their provenance, methods, scope, and limitations. Do not discard inconvenient evidence or force consensus. Investigate whether differences arise from population, measurement, assumptions, model, or genuine contradiction.

### Q63. Can an append-only log guarantee integrity?
**A.** Append-only application behavior can make changes easier to detect and audit, but it does not by itself prevent a privileged operator from altering storage or backups. Stronger assurance requires separately controlled infrastructure, independent retention, access controls, key custody, and tested recovery.

---

## 7. AI, agents, active learning, and automation

### Q64. What role do AI agents play?
**A.** Agents may assist with literature analysis, representation, hypothesis generation, method selection, experiment planning, simulation, red-team review, verification preparation, and synthesis. Each agent should have a defined input/output contract, permissions, evidence requirements, and failure behavior.

### Q65. Can an AI agent execute experiments?
**A.** Only when an explicitly configured and authorized tool adapter permits it. A plan or recommendation is not execution. Physical experiments require human authorization, safety controls, facilities, and valid operational procedures.

### Q66. What is active learning?
**A.** Active learning selects the next data point, query, or experiment expected to be informative under a declared model. Its recommendations depend on the model, candidate set, priors, likelihoods, costs, and constraints. The predicted information gain is not the same as realized information gain.

### Q67. How should agent mistakes be handled?
**A.** Record the output, inputs, model and tool versions, evidence references, and detected failure. Use independent checks, adversarial tests, counterexamples, and human review. Do not silently overwrite a prior claim or conceal a failed agent action.

### Q68. Can agents promote their own hypotheses to verified knowledge?
**A.** They should not. State transitions must be governed by explicit acceptance criteria and evidence. Generation, internal agreement, confidence scores, or repeated model outputs are not independent verification.

### Q69. What is a red-team agent expected to do?
**A.** Search for counterexamples, hidden assumptions, data leakage, invalid inference, alternative explanations, edge cases, and security weaknesses. Red-team findings should be recorded and resolved or explicitly accepted as residual risk by an authorized reviewer.

### Q70. How should automation be bounded?
**A.** Use explicit permissions, allowlisted tools, finite time and resource budgets, isolated execution environments where needed, human approval for consequential actions, durable logs, and fail-closed behavior when required evidence or authorization is missing.

---

## 8. Software engineering, integration, and contribution

### Q71. How do I install the project?
**A.** Follow the installation instructions in the repository README. The documented development path creates a virtual environment, installs the package with development dependencies, and runs the CLI and tests. Use the current README because dependencies and commands may change.

### Q72. How do I run the tests?
**A.** From the repository root, install development dependencies and run the documented test command (currently `pytest`). Also run the repository's lint and other required CI checks. Report the exact command, environment, commit, and result.

### Q73. How do I add a new domain adapter?
**A.** Define typed domain metadata and validation rules; document units, assumptions, and unsupported cases; add representative and adversarial fixtures; test invalid and missing data; and show how the adapter connects to the shared evidence and scientific-state contracts. Avoid implying that an adapter validates the science itself.

### Q74. How do I add a new solver or external tool?
**A.** Use a narrow adapter with explicit input and output schemas, version and configuration capture, resource limits, deterministic behavior where possible, error handling, and evidence retention. Add tests against known cases and independent references. Never accept a tool's “success” status as proof of scientific correctness.

### Q75. How should I contribute code?
**A.** Read the contribution and security guidance, open a focused issue or proposal when appropriate, create a branch, implement a small change, add tests and documentation, run local checks, and submit a pull request describing behavior, evidence, limitations, and acceptance criteria.

### Q76. What belongs in a pull request?
**A.** Include the problem, scope, design, files changed, tests and exact results, compatibility impact, security considerations, evidence and provenance implications, limitations, documentation updates, and follow-up work. Do not claim CI passed until the exact latest commit has passed the required checks.

### Q77. How should a bug be reported?
**A.** Include the commit or release, operating system and runtime, installation steps, exact command or API call, minimal reproducible example, expected and actual behavior, logs with secrets removed, and whether the issue is deterministic.

### Q78. How should a feature request be evaluated?
**A.** State the user problem, research workflow, affected roles, proposed contract, alternatives, scientific or security risks, measurable acceptance criteria, and what the feature must explicitly not claim. Prefer reusable interfaces over domain-specific shortcuts.

### Q79. Can IMIA integrate with university systems?
**A.** Integration may be possible through defined APIs, files, or adapters, but each connection requires an implementation and security review. Authentication, authorization, data retention, privacy, audit logging, and institutional ownership must be specified before production use.

### Q80. Is the project production-ready?
**A.** Do not infer production readiness from a successful test suite or merged PRs. Production readiness requires deployment-specific security review, operational monitoring, backup and restore exercises, access control, incident response, performance evaluation, maintenance ownership, and documented acceptance.

---

## 9. Security, privacy, ethics, and governance

### Q81. Can sensitive research data be uploaded?
**A.** Only after confirming that the environment, access controls, data-processing terms, retention, and institutional approvals are appropriate. Do not place confidential, regulated, personal, export-controlled, or otherwise restricted data in an unapproved environment.

### Q82. Does IMIA establish regulatory compliance?
**A.** No. Software features do not by themselves establish compliance with research, privacy, medical, laboratory, export-control, records, or cybersecurity requirements. Applicable obligations must be determined by qualified institutional and legal authorities.

### Q83. Who owns research data and outputs?
**A.** Ownership and permitted use depend on institutional policy, contracts, funding terms, licenses, contributor agreements, and applicable law. IMIA should record relevant licenses and source restrictions; it does not decide ownership.

### Q84. How should human-subjects research be handled?
**A.** Obtain the required ethics review and approvals before conducting research. Respect consent, privacy, data minimization, access restrictions, retention, and withdrawal requirements. A software workflow cannot substitute for an IRB or equivalent ethics committee.

### Q85. How should AI-generated text or code be disclosed?
**A.** Follow the journal, funder, university, and project policies. Maintain a record of material AI assistance, human review, source verification, code validation, and responsibility for the final work.

### Q86. What is the security boundary of cryptographic provenance?
**A.** Cryptography can protect integrity and authenticate possession of a key relative to a trusted public key. It does not automatically establish human identity, trusted time, secure hardware, operator independence, deployment isolation, or correctness of the scientific content.

### Q87. What is required for an independent trust service?
**A.** Separate administration and infrastructure, independently controlled signing keys, secure provisioning and rotation, protected backups, monitoring, authenticated transport, recovery procedures, and operational drills. A reference database or API alone does not prove independence.

---

## 10. Evaluation, benchmarks, and adoption

### Q88. How should IMIA be evaluated?
**A.** Evaluate each capability against a defined task and baseline. Use versioned datasets, preregistered protocols where appropriate, held-out cases, paired comparisons, uncertainty estimates, independent review, and reproducible artifacts. Report negative and inconclusive outcomes.

### Q89. What metrics matter?
**A.** Depending on the task: correctness against trusted references, counterexample detection, calibration, uncertainty quality, reproduction rate, provenance completeness, false-claim rate, review time, resource use, information gain, robustness, and human learning outcomes. No single metric captures scientific quality.

### Q90. What does a benchmark score establish?
**A.** It establishes measured performance on the benchmark under its stated data, protocol, baselines, and analysis. It does not automatically generalize to other datasets, disciplines, deployment settings, or scientific truth.

### Q91. Why use held-out data?
**A.** Held-out data help assess performance on cases not used to develop or tune a method. They reduce one form of evaluation bias but do not alone prove absence of leakage, representative sampling, independent curation, or external validity.

### Q92. Why preregister an experiment?
**A.** Preregistration records hypotheses, outcomes, eligibility criteria, analysis plans, and stopping rules before outcomes are known. It helps distinguish planned analyses from exploratory analyses. A stored protocol digest does not prove when it was created unless timing is independently established.

### Q93. How can a university compare IMIA with its existing workflow?
**A.** Run the same scoped tasks through both workflows. Measure time, correctness, evidence completeness, error detection, reproducibility, user effort, and costs. Use blinded or independent assessment where feasible, and report the sample size and uncertainty.

### Q94. What evidence should be required before institutional adoption?
**A.** A successful scoped pilot, documented threat model, privacy and legal review, user training, support and maintenance plan, tested backup and recovery, clear ownership, evaluation results, and explicit limitations. Adoption should be proportional to the consequences of failure.

---

## 11. Glossary

- **Claim:** A proposition whose support, scope, and status are being tracked.
- **Evidence:** An artifact or observation relevant to assessing a claim.
- **Provenance:** The origin and transformation history of an artifact.
- **Reproducibility:** Ability to rerun a specified procedure under documented conditions.
- **Independent reproduction:** Reproduction with declared, meaningful separation from the original process.
- **Hypothesis:** A proposed explanation or prediction that can be evaluated.
- **Counterexample:** A case that contradicts a claim within its stated domain and assumptions.
- **Preregistration:** A record of planned hypotheses, outcomes, methods, and analysis before results are observed.
- **Held-out evaluation:** Evaluation on cases excluded from model or method development.
- **Active learning:** Selection of informative queries or experiments under a declared model.
- **Uncertainty:** Quantified or explicitly unknown limitations in measurements, data, models, or inference.
- **Trust anchor:** A configured root of trust used to validate keys, policies, or state transitions.
- **Anti-rollback:** Controls that detect or reject a return to an older accepted state.
- **Formal verification:** Machine checking of a formal specification or proof under a defined logic and environment.
- **Domain adapter:** A component that preserves a discipline's data structures, units, assumptions, and validation boundaries.
- **TGA / Topological Gap Analysis:** A structured comparison of an observed system representation with an explicitly defined target representation to identify missing or mismatched structure.
- **TECT / epistemic control:** A governance concept for controlling how claims move between proposed, reviewed, supported, reproduced, or other declared states based on explicit evidence requirements. It is an architectural framework, not a substitute for scientific judgment.
- **BURA-Ω:** Bounded-to-Unbounded Research Architecture; an approach that starts from a validated finite foundation and opens explicitly governed research frontiers without implying infinite computation.

---

## 12. Suggested reading path

1. Start with the repository [README](../README.md) for installation, current scope, and the bounded end-to-end workflow.
2. Read [Architecture](ARCHITECTURE.md) and [Scientific State Model](SCIENTIFIC_STATE_MODEL.md) to understand system representation.
3. Read [Verification Policy](VERIFICATION_POLICY.md), [Evidence and Units](EVIDENCE_AND_UNITS.md), and [Scientific Knowledge Graph](SCIENTIFIC_KNOWLEDGE_GRAPH.md) to understand evidence boundaries.
4. Read [End-to-End Workflow](END_TO_END_WORKFLOW.md) and [Computational Experiments](COMPUTATIONAL_EXPERIMENTS.md) for the executable reference path.
5. Read [BURA-Ω](BURA_OMEGA.md) and [Advanced Intelligence Roadmap](ADVANCED_INTELLIGENCE_ROADMAP.md) for research-frontier and capability status.
6. Read [Millennium Research Program](MILLENNIUM_RESEARCH_PROGRAM.md) for the mathematical research registry and its limitations.
7. Review the tests and exact commit history before relying on a capability.

## 13. Practical learning and adoption resources

- [University Teaching Guide](UNIVERSITY_TEACHING_GUIDE.md) — course design, lesson plans, assessment, student reports, and pilot protocol.
- [Mathematics Research Curriculum](MATHEMATICS_RESEARCH_CURRICULUM.md) — proof literacy, exact and numerical methods, formal verification, counterexamples, and research capstones.
- [Multidisciplinary Domain Handbook](MULTIDISCIPLINARY_DOMAIN_HANDBOOK.md) — domain-specific metadata, validation questions, and adapter acceptance criteria.
- [Hands-on Tutorials and Verification Examples](HANDS_ON_TUTORIALS_AND_VERIFICATION.md) — practical commands, bounded computation, replay, evidence bundles, and verification boundaries.
- [Institutional Pilot and Adoption Guide](INSTITUTIONAL_ADOPTION_GUIDE.md) — staged evaluation, governance, security, privacy, and deployment review.

These resources describe recommended educational and evaluation practices. They do not imply that every described integration or institutional control is implemented in the repository.

## 14. Questions that every IMIA-assisted research report should answer

1. What exact question and domain were investigated?
2. What assumptions, definitions, and constraints were used?
3. What data and artifacts were used, and where did they originate?
4. Which method, software version, model, and configuration were used?
5. What was generated, what was executed, and what was independently checked?
6. What baselines, counterexamples, and alternative explanations were considered?
7. What uncertainty, bias, missingness, and limitations remain?
8. Which claims are proposed, tested, supported within scope, contradicted, or formally verified?
9. Can another qualified person inspect and reproduce the relevant steps?
10. What is the next falsifiable question?

---

**Core principle:** IMIA should make research more understandable and auditable—not make uncertain claims look certain. Preserve the distinction between generation, execution, evidence, verification, independent reproduction, and scientific acceptance.

---

## Additional research planning resource

For a larger discipline-organized question set, see the [525-Question Research Bank](RESEARCH_QUESTION_BANK_500.md). It contains 25 question-and-answer entries in each of 21 domains and can be used to build project-specific research plans, evidence registers, validation checklists, and review agendas. Its answers are starting points, not automated scientific judgments.
