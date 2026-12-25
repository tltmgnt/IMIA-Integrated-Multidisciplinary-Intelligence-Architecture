# IMIA Ω Research Question Bank — 525 Questions and Answers

**Version:** 1.0  
**Audience:** researchers, principal investigators, university faculty and students, mathematicians, domain scientists, research software engineers, and institutional evaluators.

> **Use and assurance note:** These are research-literacy and planning answers, not substitutes for domain expertise, peer review, ethics approval, or current repository documentation. A question bank does not imply that every workflow or integration is implemented in IMIA. Check current code, tests, and release documentation.

## How to use this bank

- Start with the domain section closest to the research problem.
- Treat answers as prompts for a study-specific protocol, not automatic decisions.
- Replace generic terms with exact variables, units, populations, and assumptions.
- Record unanswered questions as explicit research gaps.
- Keep generated suggestions separate from executed experiments and accepted findings.

## Coverage

21 domain sections × 25 entries = **525 question-and-answer entries**. Each answer is scoped to its domain descriptor and should be adapted to the actual study.


## Pure and applied mathematics

### RQ-001. How should a research question be framed?

Frame it as a testable question about mathematical objects, structures, functions, propositions, and proofs. Specify the population or system, conditions, outcome, time/space scope, and what observation would count against the proposed explanation.

### RQ-002. Which entities should be represented?

Represent the relevant mathematical objects, structures, functions, propositions, and proofs. Give each entity a stable identifier and distinguish observed entities from inferred constructs, aggregates, and model-only objects.

### RQ-003. Which measurements matter?

Prioritize exact symbolic expressions, rational values, numerical approximations, and formal proof objects. For each quantity record its operational definition, unit or scale, instrument or derivation, sampling frequency, and known detection limits.

### RQ-004. How should units and scales be handled?

Preserve native units and scales for exact symbolic expressions, rational values, numerical approximations, and formal proof objects; document every conversion and coordinate/time convention. Reject comparisons that are dimensionally or semantically incompatible.

### RQ-005. What belongs in the source register?

Record deduction, algebraic and analytic methods, combinatorics, optimization, exact computation, and proof assistants. Include source identity, version, access date where relevant, license or permission, transformations, and the exact link from each claim to its supporting artifact.

### RQ-006. How should a study design be chosen?

Choose among definitions, quantifiers, domains, lemmas, boundary cases, and independent proof review based on the question, feasible observations, assumptions, and ethical constraints. State why the design can discriminate among competing explanations.

### RQ-007. What controls or comparators are needed?

Use controls appropriate to finite examples and numerical agreement do not establish a universal theorem. Define them before analysis, explain what each control detects, and report deviations rather than quietly excluding inconvenient outcomes.

### RQ-008. How should a method be selected?

Start with definitions, quantifiers, domains, lemmas, boundary cases, and independent proof review. Compare at least one credible alternative and document assumptions, resource needs, expected failure modes, and the kind of conclusion each method can support.

### RQ-009. Which assumptions must be explicit?

State assumptions about mathematical objects, structures, functions, propositions, and proofs, measurement, sampling, boundary conditions, and model structure. Separate empirical assumptions from mathematical definitions and operational choices.

### RQ-010. What are likely confounders or nuisance factors?

Investigate proof gaps, hidden assumptions, numerical error, and dependence on imported axioms. Draw a causal or dependency diagram where useful, identify variables that influence both exposure and outcome, and explain which can or cannot be measured or controlled.

### RQ-011. How should uncertainty be reported?

Describe proof gaps, hidden assumptions, numerical error, and dependence on imported axioms and quantify uncertainty where defensible. Separate random variation, systematic error, model uncertainty, missingness, and uncertainty caused by limited coverage.

### RQ-012. What constitutes validation?

Use the relevant checks in finite examples and numerical agreement do not establish a universal theorem. Validation must target the intended claim and use data or checks not merely recycled from model construction; state the scope and limits of each check.

### RQ-013. How should negative results be handled?

Preserve null, failed, and contradictory findings with the same provenance as positive results. Explain whether they challenge the hypothesis, reveal a method limitation, or leave the question unresolved.

### RQ-014. What is required for reproducibility?

Retain deduction, algebraic and analytic methods, combinatorics, optimization, exact computation, and proof assistants, plus code, dependencies, configuration, random seeds where applicable, protocols, logs, and outputs. State which parts can be rerun and which depend on unavailable physical or contextual conditions.

### RQ-015. When is a reproduction independent?

Independence requires meaningful separation of personnel, implementation, data handling, or analytic decisions appropriate to the claim. A replay by the original pipeline is useful but is not automatically independent.

### RQ-016. How can counterexamples be sought?

Search boundary conditions, unusual cases, alternative settings, and known failure modes for mathematical objects, structures, functions, propositions, and proofs. Verify a candidate against the exact assumptions before treating it as a refutation.

### RQ-017. What is needed for a causal claim?

A causal conclusion needs a defensible identification strategy, temporal ordering, and assumptions appropriate to definitions, quantifiers, domains, lemmas, boundary cases, and independent proof review. Prediction, correlation, or model explanation alone is insufficient.

### RQ-018. How should models be documented?

Document model purpose, inputs, outputs, assumptions, calibration, training or fitting data, version, intended domain, and known failure modes. Compare model outputs with observed exact symbolic expressions, rational values, numerical approximations, and formal proof objects without conflating them.

### RQ-019. How should a benchmark be designed?

Build a benchmark around representative tasks, trusted reference outcomes, baselines, held-out cases, and predeclared metrics. Include edge cases and report sample size, uncertainty, and coverage.

### RQ-020. What is an appropriate role for AI?

AI may help organize mathematical objects, structures, functions, propositions, and proofs, propose hypotheses, draft analysis plans, or identify candidate methods. A qualified researcher must verify sources, calculations, permissions, and interpretations before accepting a claim.

### RQ-021. What should an evidence record contain?

Link the claim to deduction, algebraic and analytic methods, combinatorics, optimization, exact computation, and proof assistants, the method, assumptions, execution record, results, checks, uncertainty, and reviewer decisions. A digest detects byte changes relative to a recorded digest; it does not prove truth.

### RQ-022. Which governance requirements apply?

Apply academic integrity, attribution, and honest representation of partial results. Identify accountable owners, permitted uses, approvals, retention, access controls, conflict disclosures, and escalation procedures before collecting or processing restricted data.

### RQ-023. How can disciplines be combined safely?

When combining mathematical objects, structures, functions, propositions, and proofs with another field, define explicit mappings, units, identifiers, and assumptions. Keep incompatible semantics visible and require domain-expert review of the translation.

### RQ-024. What are common failure modes?

Watch for the exact statement, definitions, coefficient domains, proof dependencies, and toolchain. Also test missing data, invalid units, selection effects, data leakage, unrecorded transformations, and conclusions broader than the study design supports.

### RQ-025. How should conclusions be written?

State the result only within the observed domain and assumptions. Distinguish measured findings, model-based inferences, bounded computations, formal proofs, and unresolved hypotheses; identify the next discriminating test.


## Computer science and software engineering

### RQ-026. How should a research question be framed?

Frame it as a testable question about programs, algorithms, data structures, interfaces, execution environments, and users. Specify the population or system, conditions, outcome, time/space scope, and what observation would count against the proposed explanation.

### RQ-027. Which entities should be represented?

Represent the relevant programs, algorithms, data structures, interfaces, execution environments, and users. Give each entity a stable identifier and distinguish observed entities from inferred constructs, aggregates, and model-only objects.

### RQ-028. Which measurements matter?

Prioritize test outcomes, runtime, memory, traces, coverage, correctness properties, and failure rates. For each quantity record its operational definition, unit or scale, instrument or derivation, sampling frequency, and known detection limits.

### RQ-029. How should units and scales be handled?

Preserve native units and scales for test outcomes, runtime, memory, traces, coverage, correctness properties, and failure rates; document every conversion and coordinate/time convention. Reject comparisons that are dimensionally or semantically incompatible.

### RQ-030. What belongs in the source register?

Record specification, static analysis, testing, model checking, benchmarking, and formal verification. Include source identity, version, access date where relevant, license or permission, transformations, and the exact link from each claim to its supporting artifact.

### RQ-031. How should a study design be chosen?

Choose among independent oracles, adversarial inputs, invariants, regression suites, and deployment-like environments based on the question, feasible observations, assumptions, and ethical constraints. State why the design can discriminate among competing explanations.

### RQ-032. What controls or comparators are needed?

Use controls appropriate to passing tests do not prove correctness for all inputs or all environments. Define them before analysis, explain what each control detects, and report deviations rather than quietly excluding inconvenient outcomes.

### RQ-033. How should a method be selected?

Start with independent oracles, adversarial inputs, invariants, regression suites, and deployment-like environments. Compare at least one credible alternative and document assumptions, resource needs, expected failure modes, and the kind of conclusion each method can support.

### RQ-034. Which assumptions must be explicit?

State assumptions about programs, algorithms, data structures, interfaces, execution environments, and users, measurement, sampling, boundary conditions, and model structure. Separate empirical assumptions from mathematical definitions and operational choices.

### RQ-035. What are likely confounders or nuisance factors?

Investigate nondeterminism, dependency drift, untested states, and environment differences. Draw a causal or dependency diagram where useful, identify variables that influence both exposure and outcome, and explain which can or cannot be measured or controlled.

### RQ-036. How should uncertainty be reported?

Describe nondeterminism, dependency drift, untested states, and environment differences and quantify uncertainty where defensible. Separate random variation, systematic error, model uncertainty, missingness, and uncertainty caused by limited coverage.

### RQ-037. What constitutes validation?

Use the relevant checks in passing tests do not prove correctness for all inputs or all environments. Validation must target the intended claim and use data or checks not merely recycled from model construction; state the scope and limits of each check.

### RQ-038. How should negative results be handled?

Preserve null, failed, and contradictory findings with the same provenance as positive results. Explain whether they challenge the hypothesis, reveal a method limitation, or leave the question unresolved.

### RQ-039. What is required for reproducibility?

Retain specification, static analysis, testing, model checking, benchmarking, and formal verification, plus code, dependencies, configuration, random seeds where applicable, protocols, logs, and outputs. State which parts can be rerun and which depend on unavailable physical or contextual conditions.

### RQ-040. When is a reproduction independent?

Independence requires meaningful separation of personnel, implementation, data handling, or analytic decisions appropriate to the claim. A replay by the original pipeline is useful but is not automatically independent.

### RQ-041. How can counterexamples be sought?

Search boundary conditions, unusual cases, alternative settings, and known failure modes for programs, algorithms, data structures, interfaces, execution environments, and users. Verify a candidate against the exact assumptions before treating it as a refutation.

### RQ-042. What is needed for a causal claim?

A causal conclusion needs a defensible identification strategy, temporal ordering, and assumptions appropriate to independent oracles, adversarial inputs, invariants, regression suites, and deployment-like environments. Prediction, correlation, or model explanation alone is insufficient.

### RQ-043. How should models be documented?

Document model purpose, inputs, outputs, assumptions, calibration, training or fitting data, version, intended domain, and known failure modes. Compare model outputs with observed test outcomes, runtime, memory, traces, coverage, correctness properties, and failure rates without conflating them.

### RQ-044. How should a benchmark be designed?

Build a benchmark around representative tasks, trusted reference outcomes, baselines, held-out cases, and predeclared metrics. Include edge cases and report sample size, uncertainty, and coverage.

### RQ-045. What is an appropriate role for AI?

AI may help organize programs, algorithms, data structures, interfaces, execution environments, and users, propose hypotheses, draft analysis plans, or identify candidate methods. A qualified researcher must verify sources, calculations, permissions, and interpretations before accepting a claim.

### RQ-046. What should an evidence record contain?

Link the claim to specification, static analysis, testing, model checking, benchmarking, and formal verification, the method, assumptions, execution record, results, checks, uncertainty, and reviewer decisions. A digest detects byte changes relative to a recorded digest; it does not prove truth.

### RQ-047. Which governance requirements apply?

Apply secure development, accessibility, licensing, privacy, and responsible disclosure. Identify accountable owners, permitted uses, approvals, retention, access controls, conflict disclosures, and escalation procedures before collecting or processing restricted data.

### RQ-048. How can disciplines be combined safely?

When combining programs, algorithms, data structures, interfaces, execution environments, and users with another field, define explicit mappings, units, identifiers, and assumptions. Keep incompatible semantics visible and require domain-expert review of the translation.

### RQ-049. What are common failure modes?

Watch for source commit, dependency lock, configuration, inputs, logs, and artifact digests. Also test missing data, invalid units, selection effects, data leakage, unrecorded transformations, and conclusions broader than the study design supports.

### RQ-050. How should conclusions be written?

State the result only within the observed domain and assumptions. Distinguish measured findings, model-based inferences, bounded computations, formal proofs, and unresolved hypotheses; identify the next discriminating test.


## Physics

### RQ-051. How should a research question be framed?

Frame it as a testable question about physical systems, fields, particles, instruments, boundary conditions, and observables. Specify the population or system, conditions, outcome, time/space scope, and what observation would count against the proposed explanation.

### RQ-052. Which entities should be represented?

Represent the relevant physical systems, fields, particles, instruments, boundary conditions, and observables. Give each entity a stable identifier and distinguish observed entities from inferred constructs, aggregates, and model-only objects.

### RQ-053. Which measurements matter?

Prioritize calibrated sensor readings, SI quantities, uncertainty intervals, and derived physical parameters. For each quantity record its operational definition, unit or scale, instrument or derivation, sampling frequency, and known detection limits.

### RQ-054. How should units and scales be handled?

Preserve native units and scales for calibrated sensor readings, SI quantities, uncertainty intervals, and derived physical parameters; document every conversion and coordinate/time convention. Reject comparisons that are dimensionally or semantically incompatible.

### RQ-055. What belongs in the source register?

Record analytical models, dimensional analysis, controlled experiments, simulation, and validated numerics. Include source identity, version, access date where relevant, license or permission, transformations, and the exact link from each claim to its supporting artifact.

### RQ-056. How should a study design be chosen?

Choose among dimensional consistency, calibration, conservation laws, uncertainty budgets, and independent measurement based on the question, feasible observations, assumptions, and ethical constraints. State why the design can discriminate among competing explanations.

### RQ-057. What controls or comparators are needed?

Use controls appropriate to a good fit over observed conditions does not prove the proposed physical mechanism. Define them before analysis, explain what each control detects, and report deviations rather than quietly excluding inconvenient outcomes.

### RQ-058. How should a method be selected?

Start with dimensional consistency, calibration, conservation laws, uncertainty budgets, and independent measurement. Compare at least one credible alternative and document assumptions, resource needs, expected failure modes, and the kind of conclusion each method can support.

### RQ-059. Which assumptions must be explicit?

State assumptions about physical systems, fields, particles, instruments, boundary conditions, and observables, measurement, sampling, boundary conditions, and model structure. Separate empirical assumptions from mathematical definitions and operational choices.

### RQ-060. What are likely confounders or nuisance factors?

Investigate measurement noise, systematic bias, model approximation, and unobserved regimes. Draw a causal or dependency diagram where useful, identify variables that influence both exposure and outcome, and explain which can or cannot be measured or controlled.

### RQ-061. How should uncertainty be reported?

Describe measurement noise, systematic bias, model approximation, and unobserved regimes and quantify uncertainty where defensible. Separate random variation, systematic error, model uncertainty, missingness, and uncertainty caused by limited coverage.

### RQ-062. What constitutes validation?

Use the relevant checks in a good fit over observed conditions does not prove the proposed physical mechanism. Validation must target the intended claim and use data or checks not merely recycled from model construction; state the scope and limits of each check.

### RQ-063. How should negative results be handled?

Preserve null, failed, and contradictory findings with the same provenance as positive results. Explain whether they challenge the hypothesis, reveal a method limitation, or leave the question unresolved.

### RQ-064. What is required for reproducibility?

Retain analytical models, dimensional analysis, controlled experiments, simulation, and validated numerics, plus code, dependencies, configuration, random seeds where applicable, protocols, logs, and outputs. State which parts can be rerun and which depend on unavailable physical or contextual conditions.

### RQ-065. When is a reproduction independent?

Independence requires meaningful separation of personnel, implementation, data handling, or analytic decisions appropriate to the claim. A replay by the original pipeline is useful but is not automatically independent.

### RQ-066. How can counterexamples be sought?

Search boundary conditions, unusual cases, alternative settings, and known failure modes for physical systems, fields, particles, instruments, boundary conditions, and observables. Verify a candidate against the exact assumptions before treating it as a refutation.

### RQ-067. What is needed for a causal claim?

A causal conclusion needs a defensible identification strategy, temporal ordering, and assumptions appropriate to dimensional consistency, calibration, conservation laws, uncertainty budgets, and independent measurement. Prediction, correlation, or model explanation alone is insufficient.

### RQ-068. How should models be documented?

Document model purpose, inputs, outputs, assumptions, calibration, training or fitting data, version, intended domain, and known failure modes. Compare model outputs with observed calibrated sensor readings, SI quantities, uncertainty intervals, and derived physical parameters without conflating them.

### RQ-069. How should a benchmark be designed?

Build a benchmark around representative tasks, trusted reference outcomes, baselines, held-out cases, and predeclared metrics. Include edge cases and report sample size, uncertainty, and coverage.

### RQ-070. What is an appropriate role for AI?

AI may help organize physical systems, fields, particles, instruments, boundary conditions, and observables, propose hypotheses, draft analysis plans, or identify candidate methods. A qualified researcher must verify sources, calculations, permissions, and interpretations before accepting a claim.

### RQ-071. What should an evidence record contain?

Link the claim to analytical models, dimensional analysis, controlled experiments, simulation, and validated numerics, the method, assumptions, execution record, results, checks, uncertainty, and reviewer decisions. A digest detects byte changes relative to a recorded digest; it does not prove truth.

### RQ-072. Which governance requirements apply?

Apply laboratory safety and transparent reporting. Identify accountable owners, permitted uses, approvals, retention, access controls, conflict disclosures, and escalation procedures before collecting or processing restricted data.

### RQ-073. How can disciplines be combined safely?

When combining physical systems, fields, particles, instruments, boundary conditions, and observables with another field, define explicit mappings, units, identifiers, and assumptions. Keep incompatible semantics visible and require domain-expert review of the translation.

### RQ-074. What are common failure modes?

Watch for instrument calibration, sample conditions, units, reference frames, model version, and raw measurements. Also test missing data, invalid units, selection effects, data leakage, unrecorded transformations, and conclusions broader than the study design supports.

### RQ-075. How should conclusions be written?

State the result only within the observed domain and assumptions. Distinguish measured findings, model-based inferences, bounded computations, formal proofs, and unresolved hypotheses; identify the next discriminating test.


## Astronomy and astrophysics

### RQ-076. How should a research question be framed?

Frame it as a testable question about celestial sources, fields, detectors, surveys, cosmological models, and observation campaigns. Specify the population or system, conditions, outcome, time/space scope, and what observation would count against the proposed explanation.

### RQ-077. Which entities should be represented?

Represent the relevant celestial sources, fields, detectors, surveys, cosmological models, and observation campaigns. Give each entity a stable identifier and distinguish observed entities from inferred constructs, aggregates, and model-only objects.

### RQ-078. Which measurements matter?

Prioritize fluxes, spectra, redshifts, angular positions, time series, and uncertainty estimates. For each quantity record its operational definition, unit or scale, instrument or derivation, sampling frequency, and known detection limits.

### RQ-079. How should units and scales be handled?

Preserve native units and scales for fluxes, spectra, redshifts, angular positions, time series, and uncertainty estimates; document every conversion and coordinate/time convention. Reject comparisons that are dimensionally or semantically incompatible.

### RQ-080. What belongs in the source register?

Record observational inference, statistical modeling, physical simulation, signal processing, and survey analysis. Include source identity, version, access date where relevant, license or permission, transformations, and the exact link from each claim to its supporting artifact.

### RQ-081. How should a study design be chosen?

Choose among calibration pipelines, selection functions, independent catalogs, uncertainty propagation, and known-source checks based on the question, feasible observations, assumptions, and ethical constraints. State why the design can discriminate among competing explanations.

### RQ-082. What controls or comparators are needed?

Use controls appropriate to correlation in survey data does not by itself identify a unique astrophysical cause. Define them before analysis, explain what each control detects, and report deviations rather than quietly excluding inconvenient outcomes.

### RQ-083. How should a method be selected?

Start with calibration pipelines, selection functions, independent catalogs, uncertainty propagation, and known-source checks. Compare at least one credible alternative and document assumptions, resource needs, expected failure modes, and the kind of conclusion each method can support.

### RQ-084. Which assumptions must be explicit?

State assumptions about celestial sources, fields, detectors, surveys, cosmological models, and observation campaigns, measurement, sampling, boundary conditions, and model structure. Separate empirical assumptions from mathematical definitions and operational choices.

### RQ-085. What are likely confounders or nuisance factors?

Investigate instrument sensitivity, foreground contamination, selection effects, and model degeneracy. Draw a causal or dependency diagram where useful, identify variables that influence both exposure and outcome, and explain which can or cannot be measured or controlled.

### RQ-086. How should uncertainty be reported?

Describe instrument sensitivity, foreground contamination, selection effects, and model degeneracy and quantify uncertainty where defensible. Separate random variation, systematic error, model uncertainty, missingness, and uncertainty caused by limited coverage.

### RQ-087. What constitutes validation?

Use the relevant checks in correlation in survey data does not by itself identify a unique astrophysical cause. Validation must target the intended claim and use data or checks not merely recycled from model construction; state the scope and limits of each check.

### RQ-088. How should negative results be handled?

Preserve null, failed, and contradictory findings with the same provenance as positive results. Explain whether they challenge the hypothesis, reveal a method limitation, or leave the question unresolved.

### RQ-089. What is required for reproducibility?

Retain observational inference, statistical modeling, physical simulation, signal processing, and survey analysis, plus code, dependencies, configuration, random seeds where applicable, protocols, logs, and outputs. State which parts can be rerun and which depend on unavailable physical or contextual conditions.

### RQ-090. When is a reproduction independent?

Independence requires meaningful separation of personnel, implementation, data handling, or analytic decisions appropriate to the claim. A replay by the original pipeline is useful but is not automatically independent.

### RQ-091. How can counterexamples be sought?

Search boundary conditions, unusual cases, alternative settings, and known failure modes for celestial sources, fields, detectors, surveys, cosmological models, and observation campaigns. Verify a candidate against the exact assumptions before treating it as a refutation.

### RQ-092. What is needed for a causal claim?

A causal conclusion needs a defensible identification strategy, temporal ordering, and assumptions appropriate to calibration pipelines, selection functions, independent catalogs, uncertainty propagation, and known-source checks. Prediction, correlation, or model explanation alone is insufficient.

### RQ-093. How should models be documented?

Document model purpose, inputs, outputs, assumptions, calibration, training or fitting data, version, intended domain, and known failure modes. Compare model outputs with observed fluxes, spectra, redshifts, angular positions, time series, and uncertainty estimates without conflating them.

### RQ-094. How should a benchmark be designed?

Build a benchmark around representative tasks, trusted reference outcomes, baselines, held-out cases, and predeclared metrics. Include edge cases and report sample size, uncertainty, and coverage.

### RQ-095. What is an appropriate role for AI?

AI may help organize celestial sources, fields, detectors, surveys, cosmological models, and observation campaigns, propose hypotheses, draft analysis plans, or identify candidate methods. A qualified researcher must verify sources, calculations, permissions, and interpretations before accepting a claim.

### RQ-096. What should an evidence record contain?

Link the claim to observational inference, statistical modeling, physical simulation, signal processing, and survey analysis, the method, assumptions, execution record, results, checks, uncertainty, and reviewer decisions. A digest detects byte changes relative to a recorded digest; it does not prove truth.

### RQ-097. Which governance requirements apply?

Apply data-use agreements, observatory policies, and transparent treatment of contested findings. Identify accountable owners, permitted uses, approvals, retention, access controls, conflict disclosures, and escalation procedures before collecting or processing restricted data.

### RQ-098. How can disciplines be combined safely?

When combining celestial sources, fields, detectors, surveys, cosmological models, and observation campaigns with another field, define explicit mappings, units, identifiers, and assumptions. Keep incompatible semantics visible and require domain-expert review of the translation.

### RQ-099. What are common failure modes?

Watch for telescope/instrument, observation time, calibration, data release, processing pipeline, and sky coordinates. Also test missing data, invalid units, selection effects, data leakage, unrecorded transformations, and conclusions broader than the study design supports.

### RQ-100. How should conclusions be written?

State the result only within the observed domain and assumptions. Distinguish measured findings, model-based inferences, bounded computations, formal proofs, and unresolved hypotheses; identify the next discriminating test.


## Chemistry

### RQ-101. How should a research question be framed?

Frame it as a testable question about molecules, reactions, compounds, phases, samples, and laboratory procedures. Specify the population or system, conditions, outcome, time/space scope, and what observation would count against the proposed explanation.

### RQ-102. Which entities should be represented?

Represent the relevant molecules, reactions, compounds, phases, samples, and laboratory procedures. Give each entity a stable identifier and distinguish observed entities from inferred constructs, aggregates, and model-only objects.

### RQ-103. Which measurements matter?

Prioritize concentrations, yields, spectra, temperatures, pressures, and calibrated instrument outputs. For each quantity record its operational definition, unit or scale, instrument or derivation, sampling frequency, and known detection limits.

### RQ-104. How should units and scales be handled?

Preserve native units and scales for concentrations, yields, spectra, temperatures, pressures, and calibrated instrument outputs; document every conversion and coordinate/time convention. Reject comparisons that are dimensionally or semantically incompatible.

### RQ-105. What belongs in the source register?

Record stoichiometric analysis, spectroscopy, kinetics, thermodynamics, synthesis, and computational chemistry. Include source identity, version, access date where relevant, license or permission, transformations, and the exact link from each claim to its supporting artifact.

### RQ-106. How should a study design be chosen?

Choose among mass balance, reference standards, replicate experiments, purity checks, and orthogonal measurements based on the question, feasible observations, assumptions, and ethical constraints. State why the design can discriminate among competing explanations.

### RQ-107. What controls or comparators are needed?

Use controls appropriate to a predicted reaction or spectral match does not establish laboratory yield or safety. Define them before analysis, explain what each control detects, and report deviations rather than quietly excluding inconvenient outcomes.

### RQ-108. How should a method be selected?

Start with mass balance, reference standards, replicate experiments, purity checks, and orthogonal measurements. Compare at least one credible alternative and document assumptions, resource needs, expected failure modes, and the kind of conclusion each method can support.

### RQ-109. Which assumptions must be explicit?

State assumptions about molecules, reactions, compounds, phases, samples, and laboratory procedures, measurement, sampling, boundary conditions, and model structure. Separate empirical assumptions from mathematical definitions and operational choices.

### RQ-110. What are likely confounders or nuisance factors?

Investigate impurities, instrument limits, reaction variability, and model approximations. Draw a causal or dependency diagram where useful, identify variables that influence both exposure and outcome, and explain which can or cannot be measured or controlled.

### RQ-111. How should uncertainty be reported?

Describe impurities, instrument limits, reaction variability, and model approximations and quantify uncertainty where defensible. Separate random variation, systematic error, model uncertainty, missingness, and uncertainty caused by limited coverage.

### RQ-112. What constitutes validation?

Use the relevant checks in a predicted reaction or spectral match does not establish laboratory yield or safety. Validation must target the intended claim and use data or checks not merely recycled from model construction; state the scope and limits of each check.

### RQ-113. How should negative results be handled?

Preserve null, failed, and contradictory findings with the same provenance as positive results. Explain whether they challenge the hypothesis, reveal a method limitation, or leave the question unresolved.

### RQ-114. What is required for reproducibility?

Retain stoichiometric analysis, spectroscopy, kinetics, thermodynamics, synthesis, and computational chemistry, plus code, dependencies, configuration, random seeds where applicable, protocols, logs, and outputs. State which parts can be rerun and which depend on unavailable physical or contextual conditions.

### RQ-115. When is a reproduction independent?

Independence requires meaningful separation of personnel, implementation, data handling, or analytic decisions appropriate to the claim. A replay by the original pipeline is useful but is not automatically independent.

### RQ-116. How can counterexamples be sought?

Search boundary conditions, unusual cases, alternative settings, and known failure modes for molecules, reactions, compounds, phases, samples, and laboratory procedures. Verify a candidate against the exact assumptions before treating it as a refutation.

### RQ-117. What is needed for a causal claim?

A causal conclusion needs a defensible identification strategy, temporal ordering, and assumptions appropriate to mass balance, reference standards, replicate experiments, purity checks, and orthogonal measurements. Prediction, correlation, or model explanation alone is insufficient.

### RQ-118. How should models be documented?

Document model purpose, inputs, outputs, assumptions, calibration, training or fitting data, version, intended domain, and known failure modes. Compare model outputs with observed concentrations, yields, spectra, temperatures, pressures, and calibrated instrument outputs without conflating them.

### RQ-119. How should a benchmark be designed?

Build a benchmark around representative tasks, trusted reference outcomes, baselines, held-out cases, and predeclared metrics. Include edge cases and report sample size, uncertainty, and coverage.

### RQ-120. What is an appropriate role for AI?

AI may help organize molecules, reactions, compounds, phases, samples, and laboratory procedures, propose hypotheses, draft analysis plans, or identify candidate methods. A qualified researcher must verify sources, calculations, permissions, and interpretations before accepting a claim.

### RQ-121. What should an evidence record contain?

Link the claim to stoichiometric analysis, spectroscopy, kinetics, thermodynamics, synthesis, and computational chemistry, the method, assumptions, execution record, results, checks, uncertainty, and reviewer decisions. A digest detects byte changes relative to a recorded digest; it does not prove truth.

### RQ-122. Which governance requirements apply?

Apply chemical hygiene, hazard assessment, waste handling, and institutional safety approval. Identify accountable owners, permitted uses, approvals, retention, access controls, conflict disclosures, and escalation procedures before collecting or processing restricted data.

### RQ-123. How can disciplines be combined safely?

When combining molecules, reactions, compounds, phases, samples, and laboratory procedures with another field, define explicit mappings, units, identifiers, and assumptions. Keep incompatible semantics visible and require domain-expert review of the translation.

### RQ-124. What are common failure modes?

Watch for reagent identity and lot, sample preparation, conditions, instrument settings, and raw spectra. Also test missing data, invalid units, selection effects, data leakage, unrecorded transformations, and conclusions broader than the study design supports.

### RQ-125. How should conclusions be written?

State the result only within the observed domain and assumptions. Distinguish measured findings, model-based inferences, bounded computations, formal proofs, and unresolved hypotheses; identify the next discriminating test.


## Materials science

### RQ-126. How should a research question be framed?

Frame it as a testable question about materials, microstructures, defects, interfaces, processing steps, and test specimens. Specify the population or system, conditions, outcome, time/space scope, and what observation would count against the proposed explanation.

### RQ-127. Which entities should be represented?

Represent the relevant materials, microstructures, defects, interfaces, processing steps, and test specimens. Give each entity a stable identifier and distinguish observed entities from inferred constructs, aggregates, and model-only objects.

### RQ-128. Which measurements matter?

Prioritize composition, dimensions, mechanical properties, thermal response, and microscopy measurements. For each quantity record its operational definition, unit or scale, instrument or derivation, sampling frequency, and known detection limits.

### RQ-129. How should units and scales be handled?

Preserve native units and scales for composition, dimensions, mechanical properties, thermal response, and microscopy measurements; document every conversion and coordinate/time convention. Reject comparisons that are dimensionally or semantically incompatible.

### RQ-130. What belongs in the source register?

Record characterization, materials modeling, mechanical testing, microscopy, and process experiments. Include source identity, version, access date where relevant, license or permission, transformations, and the exact link from each claim to its supporting artifact.

### RQ-131. How should a study design be chosen?

Choose among specimen traceability, calibrated equipment, repeat tests, standards, and microstructure-property consistency based on the question, feasible observations, assumptions, and ethical constraints. State why the design can discriminate among competing explanations.

### RQ-132. What controls or comparators are needed?

Use controls appropriate to a simulation or coupon test may not predict full-scale service performance. Define them before analysis, explain what each control detects, and report deviations rather than quietly excluding inconvenient outcomes.

### RQ-133. How should a method be selected?

Start with specimen traceability, calibrated equipment, repeat tests, standards, and microstructure-property consistency. Compare at least one credible alternative and document assumptions, resource needs, expected failure modes, and the kind of conclusion each method can support.

### RQ-134. Which assumptions must be explicit?

State assumptions about materials, microstructures, defects, interfaces, processing steps, and test specimens, measurement, sampling, boundary conditions, and model structure. Separate empirical assumptions from mathematical definitions and operational choices.

### RQ-135. What are likely confounders or nuisance factors?

Investigate batch variation, defects, anisotropy, environmental exposure, and measurement uncertainty. Draw a causal or dependency diagram where useful, identify variables that influence both exposure and outcome, and explain which can or cannot be measured or controlled.

### RQ-136. How should uncertainty be reported?

Describe batch variation, defects, anisotropy, environmental exposure, and measurement uncertainty and quantify uncertainty where defensible. Separate random variation, systematic error, model uncertainty, missingness, and uncertainty caused by limited coverage.

### RQ-137. What constitutes validation?

Use the relevant checks in a simulation or coupon test may not predict full-scale service performance. Validation must target the intended claim and use data or checks not merely recycled from model construction; state the scope and limits of each check.

### RQ-138. How should negative results be handled?

Preserve null, failed, and contradictory findings with the same provenance as positive results. Explain whether they challenge the hypothesis, reveal a method limitation, or leave the question unresolved.

### RQ-139. What is required for reproducibility?

Retain characterization, materials modeling, mechanical testing, microscopy, and process experiments, plus code, dependencies, configuration, random seeds where applicable, protocols, logs, and outputs. State which parts can be rerun and which depend on unavailable physical or contextual conditions.

### RQ-140. When is a reproduction independent?

Independence requires meaningful separation of personnel, implementation, data handling, or analytic decisions appropriate to the claim. A replay by the original pipeline is useful but is not automatically independent.

### RQ-141. How can counterexamples be sought?

Search boundary conditions, unusual cases, alternative settings, and known failure modes for materials, microstructures, defects, interfaces, processing steps, and test specimens. Verify a candidate against the exact assumptions before treating it as a refutation.

### RQ-142. What is needed for a causal claim?

A causal conclusion needs a defensible identification strategy, temporal ordering, and assumptions appropriate to specimen traceability, calibrated equipment, repeat tests, standards, and microstructure-property consistency. Prediction, correlation, or model explanation alone is insufficient.

### RQ-143. How should models be documented?

Document model purpose, inputs, outputs, assumptions, calibration, training or fitting data, version, intended domain, and known failure modes. Compare model outputs with observed composition, dimensions, mechanical properties, thermal response, and microscopy measurements without conflating them.

### RQ-144. How should a benchmark be designed?

Build a benchmark around representative tasks, trusted reference outcomes, baselines, held-out cases, and predeclared metrics. Include edge cases and report sample size, uncertainty, and coverage.

### RQ-145. What is an appropriate role for AI?

AI may help organize materials, microstructures, defects, interfaces, processing steps, and test specimens, propose hypotheses, draft analysis plans, or identify candidate methods. A qualified researcher must verify sources, calculations, permissions, and interpretations before accepting a claim.

### RQ-146. What should an evidence record contain?

Link the claim to characterization, materials modeling, mechanical testing, microscopy, and process experiments, the method, assumptions, execution record, results, checks, uncertainty, and reviewer decisions. A digest detects byte changes relative to a recorded digest; it does not prove truth.

### RQ-147. Which governance requirements apply?

Apply worker safety, environmental handling, and lifecycle impacts. Identify accountable owners, permitted uses, approvals, retention, access controls, conflict disclosures, and escalation procedures before collecting or processing restricted data.

### RQ-148. How can disciplines be combined safely?

When combining materials, microstructures, defects, interfaces, processing steps, and test specimens with another field, define explicit mappings, units, identifiers, and assumptions. Keep incompatible semantics visible and require domain-expert review of the translation.

### RQ-149. What are common failure modes?

Watch for material grade, batch, processing history, specimen geometry, test standard, and instrument calibration. Also test missing data, invalid units, selection effects, data leakage, unrecorded transformations, and conclusions broader than the study design supports.

### RQ-150. How should conclusions be written?

State the result only within the observed domain and assumptions. Distinguish measured findings, model-based inferences, bounded computations, formal proofs, and unresolved hypotheses; identify the next discriminating test.


## Molecular and cellular biology

### RQ-151. How should a research question be framed?

Frame it as a testable question about genes, transcripts, proteins, metabolites, cells, pathways, and biological samples. Specify the population or system, conditions, outcome, time/space scope, and what observation would count against the proposed explanation.

### RQ-152. Which entities should be represented?

Represent the relevant genes, transcripts, proteins, metabolites, cells, pathways, and biological samples. Give each entity a stable identifier and distinguish observed entities from inferred constructs, aggregates, and model-only objects.

### RQ-153. Which measurements matter?

Prioritize sequencing counts, expression levels, protein abundance, phenotypes, and assay signals. For each quantity record its operational definition, unit or scale, instrument or derivation, sampling frequency, and known detection limits.

### RQ-154. How should units and scales be handled?

Preserve native units and scales for sequencing counts, expression levels, protein abundance, phenotypes, and assay signals; document every conversion and coordinate/time convention. Reject comparisons that are dimensionally or semantically incompatible.

### RQ-155. What belongs in the source register?

Record molecular assays, omics analysis, perturbation experiments, microscopy, and statistical modeling. Include source identity, version, access date where relevant, license or permission, transformations, and the exact link from each claim to its supporting artifact.

### RQ-156. How should a study design be chosen?

Choose among positive and negative controls, biological replicates, assay validation, batch checks, and orthogonal evidence based on the question, feasible observations, assumptions, and ethical constraints. State why the design can discriminate among competing explanations.

### RQ-157. What controls or comparators are needed?

Use controls appropriate to association across omics layers does not establish a causal regulatory mechanism. Define them before analysis, explain what each control detects, and report deviations rather than quietly excluding inconvenient outcomes.

### RQ-158. How should a method be selected?

Start with positive and negative controls, biological replicates, assay validation, batch checks, and orthogonal evidence. Compare at least one credible alternative and document assumptions, resource needs, expected failure modes, and the kind of conclusion each method can support.

### RQ-159. Which assumptions must be explicit?

State assumptions about genes, transcripts, proteins, metabolites, cells, pathways, and biological samples, measurement, sampling, boundary conditions, and model structure. Separate empirical assumptions from mathematical definitions and operational choices.

### RQ-160. What are likely confounders or nuisance factors?

Investigate batch effects, biological heterogeneity, sampling, detection limits, and confounding. Draw a causal or dependency diagram where useful, identify variables that influence both exposure and outcome, and explain which can or cannot be measured or controlled.

### RQ-161. How should uncertainty be reported?

Describe batch effects, biological heterogeneity, sampling, detection limits, and confounding and quantify uncertainty where defensible. Separate random variation, systematic error, model uncertainty, missingness, and uncertainty caused by limited coverage.

### RQ-162. What constitutes validation?

Use the relevant checks in association across omics layers does not establish a causal regulatory mechanism. Validation must target the intended claim and use data or checks not merely recycled from model construction; state the scope and limits of each check.

### RQ-163. How should negative results be handled?

Preserve null, failed, and contradictory findings with the same provenance as positive results. Explain whether they challenge the hypothesis, reveal a method limitation, or leave the question unresolved.

### RQ-164. What is required for reproducibility?

Retain molecular assays, omics analysis, perturbation experiments, microscopy, and statistical modeling, plus code, dependencies, configuration, random seeds where applicable, protocols, logs, and outputs. State which parts can be rerun and which depend on unavailable physical or contextual conditions.

### RQ-165. When is a reproduction independent?

Independence requires meaningful separation of personnel, implementation, data handling, or analytic decisions appropriate to the claim. A replay by the original pipeline is useful but is not automatically independent.

### RQ-166. How can counterexamples be sought?

Search boundary conditions, unusual cases, alternative settings, and known failure modes for genes, transcripts, proteins, metabolites, cells, pathways, and biological samples. Verify a candidate against the exact assumptions before treating it as a refutation.

### RQ-167. What is needed for a causal claim?

A causal conclusion needs a defensible identification strategy, temporal ordering, and assumptions appropriate to positive and negative controls, biological replicates, assay validation, batch checks, and orthogonal evidence. Prediction, correlation, or model explanation alone is insufficient.

### RQ-168. How should models be documented?

Document model purpose, inputs, outputs, assumptions, calibration, training or fitting data, version, intended domain, and known failure modes. Compare model outputs with observed sequencing counts, expression levels, protein abundance, phenotypes, and assay signals without conflating them.

### RQ-169. How should a benchmark be designed?

Build a benchmark around representative tasks, trusted reference outcomes, baselines, held-out cases, and predeclared metrics. Include edge cases and report sample size, uncertainty, and coverage.

### RQ-170. What is an appropriate role for AI?

AI may help organize genes, transcripts, proteins, metabolites, cells, pathways, and biological samples, propose hypotheses, draft analysis plans, or identify candidate methods. A qualified researcher must verify sources, calculations, permissions, and interpretations before accepting a claim.

### RQ-171. What should an evidence record contain?

Link the claim to molecular assays, omics analysis, perturbation experiments, microscopy, and statistical modeling, the method, assumptions, execution record, results, checks, uncertainty, and reviewer decisions. A digest detects byte changes relative to a recorded digest; it does not prove truth.

### RQ-172. Which governance requirements apply?

Apply biosafety, consent where human-derived samples are used, and responsible data governance. Identify accountable owners, permitted uses, approvals, retention, access controls, conflict disclosures, and escalation procedures before collecting or processing restricted data.

### RQ-173. How can disciplines be combined safely?

When combining genes, transcripts, proteins, metabolites, cells, pathways, and biological samples with another field, define explicit mappings, units, identifiers, and assumptions. Keep incompatible semantics visible and require domain-expert review of the translation.

### RQ-174. What are common failure modes?

Watch for organism, strain, reference genome, sample provenance, tissue, assay protocol, batch, and raw data. Also test missing data, invalid units, selection effects, data leakage, unrecorded transformations, and conclusions broader than the study design supports.

### RQ-175. How should conclusions be written?

State the result only within the observed domain and assumptions. Distinguish measured findings, model-based inferences, bounded computations, formal proofs, and unresolved hypotheses; identify the next discriminating test.


## Ecology and conservation

### RQ-176. How should a research question be framed?

Frame it as a testable question about species, populations, habitats, communities, interactions, and ecosystems. Specify the population or system, conditions, outcome, time/space scope, and what observation would count against the proposed explanation.

### RQ-177. Which entities should be represented?

Represent the relevant species, populations, habitats, communities, interactions, and ecosystems. Give each entity a stable identifier and distinguish observed entities from inferred constructs, aggregates, and model-only objects.

### RQ-178. Which measurements matter?

Prioritize abundance, occupancy, diversity, survival, habitat measures, and environmental covariates. For each quantity record its operational definition, unit or scale, instrument or derivation, sampling frequency, and known detection limits.

### RQ-179. How should units and scales be handled?

Preserve native units and scales for abundance, occupancy, diversity, survival, habitat measures, and environmental covariates; document every conversion and coordinate/time convention. Reject comparisons that are dimensionally or semantically incompatible.

### RQ-180. What belongs in the source register?

Record field surveys, ecological experiments, population models, remote sensing, and causal inference. Include source identity, version, access date where relevant, license or permission, transformations, and the exact link from each claim to its supporting artifact.

### RQ-181. How should a study design be chosen?

Choose among sampling design, detection probability, repeated surveys, independent sites, and sensitivity analyses based on the question, feasible observations, assumptions, and ethical constraints. State why the design can discriminate among competing explanations.

### RQ-182. What controls or comparators are needed?

Use controls appropriate to a local observational pattern may not generalize across seasons, regions, or species. Define them before analysis, explain what each control detects, and report deviations rather than quietly excluding inconvenient outcomes.

### RQ-183. How should a method be selected?

Start with sampling design, detection probability, repeated surveys, independent sites, and sensitivity analyses. Compare at least one credible alternative and document assumptions, resource needs, expected failure modes, and the kind of conclusion each method can support.

### RQ-184. Which assumptions must be explicit?

State assumptions about species, populations, habitats, communities, interactions, and ecosystems, measurement, sampling, boundary conditions, and model structure. Separate empirical assumptions from mathematical definitions and operational choices.

### RQ-185. What are likely confounders or nuisance factors?

Investigate imperfect detection, spatial dependence, temporal variability, and unmeasured drivers. Draw a causal or dependency diagram where useful, identify variables that influence both exposure and outcome, and explain which can or cannot be measured or controlled.

### RQ-186. How should uncertainty be reported?

Describe imperfect detection, spatial dependence, temporal variability, and unmeasured drivers and quantify uncertainty where defensible. Separate random variation, systematic error, model uncertainty, missingness, and uncertainty caused by limited coverage.

### RQ-187. What constitutes validation?

Use the relevant checks in a local observational pattern may not generalize across seasons, regions, or species. Validation must target the intended claim and use data or checks not merely recycled from model construction; state the scope and limits of each check.

### RQ-188. How should negative results be handled?

Preserve null, failed, and contradictory findings with the same provenance as positive results. Explain whether they challenge the hypothesis, reveal a method limitation, or leave the question unresolved.

### RQ-189. What is required for reproducibility?

Retain field surveys, ecological experiments, population models, remote sensing, and causal inference, plus code, dependencies, configuration, random seeds where applicable, protocols, logs, and outputs. State which parts can be rerun and which depend on unavailable physical or contextual conditions.

### RQ-190. When is a reproduction independent?

Independence requires meaningful separation of personnel, implementation, data handling, or analytic decisions appropriate to the claim. A replay by the original pipeline is useful but is not automatically independent.

### RQ-191. How can counterexamples be sought?

Search boundary conditions, unusual cases, alternative settings, and known failure modes for species, populations, habitats, communities, interactions, and ecosystems. Verify a candidate against the exact assumptions before treating it as a refutation.

### RQ-192. What is needed for a causal claim?

A causal conclusion needs a defensible identification strategy, temporal ordering, and assumptions appropriate to sampling design, detection probability, repeated surveys, independent sites, and sensitivity analyses. Prediction, correlation, or model explanation alone is insufficient.

### RQ-193. How should models be documented?

Document model purpose, inputs, outputs, assumptions, calibration, training or fitting data, version, intended domain, and known failure modes. Compare model outputs with observed abundance, occupancy, diversity, survival, habitat measures, and environmental covariates without conflating them.

### RQ-194. How should a benchmark be designed?

Build a benchmark around representative tasks, trusted reference outcomes, baselines, held-out cases, and predeclared metrics. Include edge cases and report sample size, uncertainty, and coverage.

### RQ-195. What is an appropriate role for AI?

AI may help organize species, populations, habitats, communities, interactions, and ecosystems, propose hypotheses, draft analysis plans, or identify candidate methods. A qualified researcher must verify sources, calculations, permissions, and interpretations before accepting a claim.

### RQ-196. What should an evidence record contain?

Link the claim to field surveys, ecological experiments, population models, remote sensing, and causal inference, the method, assumptions, execution record, results, checks, uncertainty, and reviewer decisions. A digest detects byte changes relative to a recorded digest; it does not prove truth.

### RQ-197. Which governance requirements apply?

Apply permits, animal welfare, community rights, and sensitive-species location protection. Identify accountable owners, permitted uses, approvals, retention, access controls, conflict disclosures, and escalation procedures before collecting or processing restricted data.

### RQ-198. How can disciplines be combined safely?

When combining species, populations, habitats, communities, interactions, and ecosystems with another field, define explicit mappings, units, identifiers, and assumptions. Keep incompatible semantics visible and require domain-expert review of the translation.

### RQ-199. What are common failure modes?

Watch for site coordinates at suitable precision, survey effort, season, observer, protocol, and taxonomic identifiers. Also test missing data, invalid units, selection effects, data leakage, unrecorded transformations, and conclusions broader than the study design supports.

### RQ-200. How should conclusions be written?

State the result only within the observed domain and assumptions. Distinguish measured findings, model-based inferences, bounded computations, formal proofs, and unresolved hypotheses; identify the next discriminating test.


## Climate and environmental science

### RQ-201. How should a research question be framed?

Frame it as a testable question about atmosphere, oceans, land systems, pollutants, climate variables, and coupled models. Specify the population or system, conditions, outcome, time/space scope, and what observation would count against the proposed explanation.

### RQ-202. Which entities should be represented?

Represent the relevant atmosphere, oceans, land systems, pollutants, climate variables, and coupled models. Give each entity a stable identifier and distinguish observed entities from inferred constructs, aggregates, and model-only objects.

### RQ-203. Which measurements matter?

Prioritize temperature, precipitation, emissions, concentrations, flows, and geospatial time series. For each quantity record its operational definition, unit or scale, instrument or derivation, sampling frequency, and known detection limits.

### RQ-204. How should units and scales be handled?

Preserve native units and scales for temperature, precipitation, emissions, concentrations, flows, and geospatial time series; document every conversion and coordinate/time convention. Reject comparisons that are dimensionally or semantically incompatible.

### RQ-205. What belongs in the source register?

Record monitoring, physical modeling, attribution analysis, scenario modeling, and remote sensing. Include source identity, version, access date where relevant, license or permission, transformations, and the exact link from each claim to its supporting artifact.

### RQ-206. How should a study design be chosen?

Choose among sensor calibration, station metadata, independent datasets, uncertainty ensembles, and spatial/temporal validation based on the question, feasible observations, assumptions, and ethical constraints. State why the design can discriminate among competing explanations.

### RQ-207. What controls or comparators are needed?

Use controls appropriate to a scenario projection is not an observation or a deterministic forecast. Define them before analysis, explain what each control detects, and report deviations rather than quietly excluding inconvenient outcomes.

### RQ-208. How should a method be selected?

Start with sensor calibration, station metadata, independent datasets, uncertainty ensembles, and spatial/temporal validation. Compare at least one credible alternative and document assumptions, resource needs, expected failure modes, and the kind of conclusion each method can support.

### RQ-209. Which assumptions must be explicit?

State assumptions about atmosphere, oceans, land systems, pollutants, climate variables, and coupled models, measurement, sampling, boundary conditions, and model structure. Separate empirical assumptions from mathematical definitions and operational choices.

### RQ-210. What are likely confounders or nuisance factors?

Investigate natural variability, emissions pathways, model structure, downscaling, and coverage gaps. Draw a causal or dependency diagram where useful, identify variables that influence both exposure and outcome, and explain which can or cannot be measured or controlled.

### RQ-211. How should uncertainty be reported?

Describe natural variability, emissions pathways, model structure, downscaling, and coverage gaps and quantify uncertainty where defensible. Separate random variation, systematic error, model uncertainty, missingness, and uncertainty caused by limited coverage.

### RQ-212. What constitutes validation?

Use the relevant checks in a scenario projection is not an observation or a deterministic forecast. Validation must target the intended claim and use data or checks not merely recycled from model construction; state the scope and limits of each check.

### RQ-213. How should negative results be handled?

Preserve null, failed, and contradictory findings with the same provenance as positive results. Explain whether they challenge the hypothesis, reveal a method limitation, or leave the question unresolved.

### RQ-214. What is required for reproducibility?

Retain monitoring, physical modeling, attribution analysis, scenario modeling, and remote sensing, plus code, dependencies, configuration, random seeds where applicable, protocols, logs, and outputs. State which parts can be rerun and which depend on unavailable physical or contextual conditions.

### RQ-215. When is a reproduction independent?

Independence requires meaningful separation of personnel, implementation, data handling, or analytic decisions appropriate to the claim. A replay by the original pipeline is useful but is not automatically independent.

### RQ-216. How can counterexamples be sought?

Search boundary conditions, unusual cases, alternative settings, and known failure modes for atmosphere, oceans, land systems, pollutants, climate variables, and coupled models. Verify a candidate against the exact assumptions before treating it as a refutation.

### RQ-217. What is needed for a causal claim?

A causal conclusion needs a defensible identification strategy, temporal ordering, and assumptions appropriate to sensor calibration, station metadata, independent datasets, uncertainty ensembles, and spatial/temporal validation. Prediction, correlation, or model explanation alone is insufficient.

### RQ-218. How should models be documented?

Document model purpose, inputs, outputs, assumptions, calibration, training or fitting data, version, intended domain, and known failure modes. Compare model outputs with observed temperature, precipitation, emissions, concentrations, flows, and geospatial time series without conflating them.

### RQ-219. How should a benchmark be designed?

Build a benchmark around representative tasks, trusted reference outcomes, baselines, held-out cases, and predeclared metrics. Include edge cases and report sample size, uncertainty, and coverage.

### RQ-220. What is an appropriate role for AI?

AI may help organize atmosphere, oceans, land systems, pollutants, climate variables, and coupled models, propose hypotheses, draft analysis plans, or identify candidate methods. A qualified researcher must verify sources, calculations, permissions, and interpretations before accepting a claim.

### RQ-221. What should an evidence record contain?

Link the claim to monitoring, physical modeling, attribution analysis, scenario modeling, and remote sensing, the method, assumptions, execution record, results, checks, uncertainty, and reviewer decisions. A digest detects byte changes relative to a recorded digest; it does not prove truth.

### RQ-222. Which governance requirements apply?

Apply environmental justice, community impacts, and transparent uncertainty communication. Identify accountable owners, permitted uses, approvals, retention, access controls, conflict disclosures, and escalation procedures before collecting or processing restricted data.

### RQ-223. How can disciplines be combined safely?

When combining atmosphere, oceans, land systems, pollutants, climate variables, and coupled models with another field, define explicit mappings, units, identifiers, and assumptions. Keep incompatible semantics visible and require domain-expert review of the translation.

### RQ-224. What are common failure modes?

Watch for sensor, location, coordinate system, time standard, processing version, scenario, and data release. Also test missing data, invalid units, selection effects, data leakage, unrecorded transformations, and conclusions broader than the study design supports.

### RQ-225. How should conclusions be written?

State the result only within the observed domain and assumptions. Distinguish measured findings, model-based inferences, bounded computations, formal proofs, and unresolved hypotheses; identify the next discriminating test.


## Geology and geoscience

### RQ-226. How should a research question be framed?

Frame it as a testable question about rock units, minerals, structures, faults, strata, samples, and geophysical fields. Specify the population or system, conditions, outcome, time/space scope, and what observation would count against the proposed explanation.

### RQ-227. Which entities should be represented?

Represent the relevant rock units, minerals, structures, faults, strata, samples, and geophysical fields. Give each entity a stable identifier and distinguish observed entities from inferred constructs, aggregates, and model-only objects.

### RQ-228. Which measurements matter?

Prioritize compositions, ages, depths, seismic signals, coordinates, and geochemical measurements. For each quantity record its operational definition, unit or scale, instrument or derivation, sampling frequency, and known detection limits.

### RQ-229. How should units and scales be handled?

Preserve native units and scales for compositions, ages, depths, seismic signals, coordinates, and geochemical measurements; document every conversion and coordinate/time convention. Reject comparisons that are dimensionally or semantically incompatible.

### RQ-230. What belongs in the source register?

Record field mapping, geochronology, geophysics, geochemistry, and geological modeling. Include source identity, version, access date where relevant, license or permission, transformations, and the exact link from each claim to its supporting artifact.

### RQ-231. How should a study design be chosen?

Choose among sample provenance, reference materials, stratigraphic consistency, independent dating, and field confirmation based on the question, feasible observations, assumptions, and ethical constraints. State why the design can discriminate among competing explanations.

### RQ-232. What controls or comparators are needed?

Use controls appropriate to sparse samples cannot uniquely determine an entire subsurface structure. Define them before analysis, explain what each control detects, and report deviations rather than quietly excluding inconvenient outcomes.

### RQ-233. How should a method be selected?

Start with sample provenance, reference materials, stratigraphic consistency, independent dating, and field confirmation. Compare at least one credible alternative and document assumptions, resource needs, expected failure modes, and the kind of conclusion each method can support.

### RQ-234. Which assumptions must be explicit?

State assumptions about rock units, minerals, structures, faults, strata, samples, and geophysical fields, measurement, sampling, boundary conditions, and model structure. Separate empirical assumptions from mathematical definitions and operational choices.

### RQ-235. What are likely confounders or nuisance factors?

Investigate heterogeneity, sampling bias, dating uncertainty, and inverse-problem non-uniqueness. Draw a causal or dependency diagram where useful, identify variables that influence both exposure and outcome, and explain which can or cannot be measured or controlled.

### RQ-236. How should uncertainty be reported?

Describe heterogeneity, sampling bias, dating uncertainty, and inverse-problem non-uniqueness and quantify uncertainty where defensible. Separate random variation, systematic error, model uncertainty, missingness, and uncertainty caused by limited coverage.

### RQ-237. What constitutes validation?

Use the relevant checks in sparse samples cannot uniquely determine an entire subsurface structure. Validation must target the intended claim and use data or checks not merely recycled from model construction; state the scope and limits of each check.

### RQ-238. How should negative results be handled?

Preserve null, failed, and contradictory findings with the same provenance as positive results. Explain whether they challenge the hypothesis, reveal a method limitation, or leave the question unresolved.

### RQ-239. What is required for reproducibility?

Retain field mapping, geochronology, geophysics, geochemistry, and geological modeling, plus code, dependencies, configuration, random seeds where applicable, protocols, logs, and outputs. State which parts can be rerun and which depend on unavailable physical or contextual conditions.

### RQ-240. When is a reproduction independent?

Independence requires meaningful separation of personnel, implementation, data handling, or analytic decisions appropriate to the claim. A replay by the original pipeline is useful but is not automatically independent.

### RQ-241. How can counterexamples be sought?

Search boundary conditions, unusual cases, alternative settings, and known failure modes for rock units, minerals, structures, faults, strata, samples, and geophysical fields. Verify a candidate against the exact assumptions before treating it as a refutation.

### RQ-242. What is needed for a causal claim?

A causal conclusion needs a defensible identification strategy, temporal ordering, and assumptions appropriate to sample provenance, reference materials, stratigraphic consistency, independent dating, and field confirmation. Prediction, correlation, or model explanation alone is insufficient.

### RQ-243. How should models be documented?

Document model purpose, inputs, outputs, assumptions, calibration, training or fitting data, version, intended domain, and known failure modes. Compare model outputs with observed compositions, ages, depths, seismic signals, coordinates, and geochemical measurements without conflating them.

### RQ-244. How should a benchmark be designed?

Build a benchmark around representative tasks, trusted reference outcomes, baselines, held-out cases, and predeclared metrics. Include edge cases and report sample size, uncertainty, and coverage.

### RQ-245. What is an appropriate role for AI?

AI may help organize rock units, minerals, structures, faults, strata, samples, and geophysical fields, propose hypotheses, draft analysis plans, or identify candidate methods. A qualified researcher must verify sources, calculations, permissions, and interpretations before accepting a claim.

### RQ-246. What should an evidence record contain?

Link the claim to field mapping, geochronology, geophysics, geochemistry, and geological modeling, the method, assumptions, execution record, results, checks, uncertainty, and reviewer decisions. A digest detects byte changes relative to a recorded digest; it does not prove truth.

### RQ-247. Which governance requirements apply?

Apply land access, cultural heritage protection, and environmental stewardship. Identify accountable owners, permitted uses, approvals, retention, access controls, conflict disclosures, and escalation procedures before collecting or processing restricted data.

### RQ-248. How can disciplines be combined safely?

When combining rock units, minerals, structures, faults, strata, samples, and geophysical fields with another field, define explicit mappings, units, identifiers, and assumptions. Keep incompatible semantics visible and require domain-expert review of the translation.

### RQ-249. What are common failure modes?

Watch for sample location, depth, collection method, stratigraphic context, lab protocol, and chain of custody. Also test missing data, invalid units, selection effects, data leakage, unrecorded transformations, and conclusions broader than the study design supports.

### RQ-250. How should conclusions be written?

State the result only within the observed domain and assumptions. Distinguish measured findings, model-based inferences, bounded computations, formal proofs, and unresolved hypotheses; identify the next discriminating test.


## Medicine and clinical research

### RQ-251. How should a research question be framed?

Frame it as a testable question about participants, interventions, comparators, outcomes, clinical sites, and protocols. Specify the population or system, conditions, outcome, time/space scope, and what observation would count against the proposed explanation.

### RQ-252. Which entities should be represented?

Represent the relevant participants, interventions, comparators, outcomes, clinical sites, and protocols. Give each entity a stable identifier and distinguish observed entities from inferred constructs, aggregates, and model-only objects.

### RQ-253. Which measurements matter?

Prioritize prespecified endpoints, clinical measurements, adverse events, and patient-reported outcomes. For each quantity record its operational definition, unit or scale, instrument or derivation, sampling frequency, and known detection limits.

### RQ-254. How should units and scales be handled?

Preserve native units and scales for prespecified endpoints, clinical measurements, adverse events, and patient-reported outcomes; document every conversion and coordinate/time convention. Reject comparisons that are dimensionally or semantically incompatible.

### RQ-255. What belongs in the source register?

Record clinical trial design, epidemiology, diagnostic evaluation, biostatistics, and systematic review. Include source identity, version, access date where relevant, license or permission, transformations, and the exact link from each claim to its supporting artifact.

### RQ-256. How should a study design be chosen?

Choose among ethics approval, consent, protocol adherence, blinded assessment where suitable, and external validation based on the question, feasible observations, assumptions, and ethical constraints. State why the design can discriminate among competing explanations.

### RQ-257. What controls or comparators are needed?

Use controls appropriate to research-support outputs are not clinical recommendations and do not replace qualified care. Define them before analysis, explain what each control detects, and report deviations rather than quietly excluding inconvenient outcomes.

### RQ-258. How should a method be selected?

Start with ethics approval, consent, protocol adherence, blinded assessment where suitable, and external validation. Compare at least one credible alternative and document assumptions, resource needs, expected failure modes, and the kind of conclusion each method can support.

### RQ-259. Which assumptions must be explicit?

State assumptions about participants, interventions, comparators, outcomes, clinical sites, and protocols, measurement, sampling, boundary conditions, and model structure. Separate empirical assumptions from mathematical definitions and operational choices.

### RQ-260. What are likely confounders or nuisance factors?

Investigate confounding, missingness, selection bias, measurement error, and population differences. Draw a causal or dependency diagram where useful, identify variables that influence both exposure and outcome, and explain which can or cannot be measured or controlled.

### RQ-261. How should uncertainty be reported?

Describe confounding, missingness, selection bias, measurement error, and population differences and quantify uncertainty where defensible. Separate random variation, systematic error, model uncertainty, missingness, and uncertainty caused by limited coverage.

### RQ-262. What constitutes validation?

Use the relevant checks in research-support outputs are not clinical recommendations and do not replace qualified care. Validation must target the intended claim and use data or checks not merely recycled from model construction; state the scope and limits of each check.

### RQ-263. How should negative results be handled?

Preserve null, failed, and contradictory findings with the same provenance as positive results. Explain whether they challenge the hypothesis, reveal a method limitation, or leave the question unresolved.

### RQ-264. What is required for reproducibility?

Retain clinical trial design, epidemiology, diagnostic evaluation, biostatistics, and systematic review, plus code, dependencies, configuration, random seeds where applicable, protocols, logs, and outputs. State which parts can be rerun and which depend on unavailable physical or contextual conditions.

### RQ-265. When is a reproduction independent?

Independence requires meaningful separation of personnel, implementation, data handling, or analytic decisions appropriate to the claim. A replay by the original pipeline is useful but is not automatically independent.

### RQ-266. How can counterexamples be sought?

Search boundary conditions, unusual cases, alternative settings, and known failure modes for participants, interventions, comparators, outcomes, clinical sites, and protocols. Verify a candidate against the exact assumptions before treating it as a refutation.

### RQ-267. What is needed for a causal claim?

A causal conclusion needs a defensible identification strategy, temporal ordering, and assumptions appropriate to ethics approval, consent, protocol adherence, blinded assessment where suitable, and external validation. Prediction, correlation, or model explanation alone is insufficient.

### RQ-268. How should models be documented?

Document model purpose, inputs, outputs, assumptions, calibration, training or fitting data, version, intended domain, and known failure modes. Compare model outputs with observed prespecified endpoints, clinical measurements, adverse events, and patient-reported outcomes without conflating them.

### RQ-269. How should a benchmark be designed?

Build a benchmark around representative tasks, trusted reference outcomes, baselines, held-out cases, and predeclared metrics. Include edge cases and report sample size, uncertainty, and coverage.

### RQ-270. What is an appropriate role for AI?

AI may help organize participants, interventions, comparators, outcomes, clinical sites, and protocols, propose hypotheses, draft analysis plans, or identify candidate methods. A qualified researcher must verify sources, calculations, permissions, and interpretations before accepting a claim.

### RQ-271. What should an evidence record contain?

Link the claim to clinical trial design, epidemiology, diagnostic evaluation, biostatistics, and systematic review, the method, assumptions, execution record, results, checks, uncertainty, and reviewer decisions. A digest detects byte changes relative to a recorded digest; it does not prove truth.

### RQ-272. Which governance requirements apply?

Apply human-subject protections, privacy, safety monitoring, and applicable regulatory review. Identify accountable owners, permitted uses, approvals, retention, access controls, conflict disclosures, and escalation procedures before collecting or processing restricted data.

### RQ-273. How can disciplines be combined safely?

When combining participants, interventions, comparators, outcomes, clinical sites, and protocols with another field, define explicit mappings, units, identifiers, and assumptions. Keep incompatible semantics visible and require domain-expert review of the translation.

### RQ-274. What are common failure modes?

Watch for protocol registration, eligibility criteria, site, intervention, outcome definitions, consent, and analysis plan. Also test missing data, invalid units, selection effects, data leakage, unrecorded transformations, and conclusions broader than the study design supports.

### RQ-275. How should conclusions be written?

State the result only within the observed domain and assumptions. Distinguish measured findings, model-based inferences, bounded computations, formal proofs, and unresolved hypotheses; identify the next discriminating test.


## Neuroscience

### RQ-276. How should a research question be framed?

Frame it as a testable question about neurons, circuits, brain regions, behavior, participants, and neural recordings. Specify the population or system, conditions, outcome, time/space scope, and what observation would count against the proposed explanation.

### RQ-277. Which entities should be represented?

Represent the relevant neurons, circuits, brain regions, behavior, participants, and neural recordings. Give each entity a stable identifier and distinguish observed entities from inferred constructs, aggregates, and model-only objects.

### RQ-278. Which measurements matter?

Prioritize electrophysiology, imaging signals, behavioral measures, and temporal responses. For each quantity record its operational definition, unit or scale, instrument or derivation, sampling frequency, and known detection limits.

### RQ-279. How should units and scales be handled?

Preserve native units and scales for electrophysiology, imaging signals, behavioral measures, and temporal responses; document every conversion and coordinate/time convention. Reject comparisons that are dimensionally or semantically incompatible.

### RQ-280. What belongs in the source register?

Record neural recording, imaging, perturbation, computational models, and statistical inference. Include source identity, version, access date where relevant, license or permission, transformations, and the exact link from each claim to its supporting artifact.

### RQ-281. How should a study design be chosen?

Choose among preprocessing validation, motion/artifact controls, replication, preregistered contrasts, and independent cohorts based on the question, feasible observations, assumptions, and ethical constraints. State why the design can discriminate among competing explanations.

### RQ-282. What controls or comparators are needed?

Use controls appropriate to decoding or predictive accuracy does not alone explain neural mechanism or subjective experience. Define them before analysis, explain what each control detects, and report deviations rather than quietly excluding inconvenient outcomes.

### RQ-283. How should a method be selected?

Start with preprocessing validation, motion/artifact controls, replication, preregistered contrasts, and independent cohorts. Compare at least one credible alternative and document assumptions, resource needs, expected failure modes, and the kind of conclusion each method can support.

### RQ-284. Which assumptions must be explicit?

State assumptions about neurons, circuits, brain regions, behavior, participants, and neural recordings, measurement, sampling, boundary conditions, and model structure. Separate empirical assumptions from mathematical definitions and operational choices.

### RQ-285. What are likely confounders or nuisance factors?

Investigate signal artifacts, participant variability, analytic flexibility, and reverse inference. Draw a causal or dependency diagram where useful, identify variables that influence both exposure and outcome, and explain which can or cannot be measured or controlled.

### RQ-286. How should uncertainty be reported?

Describe signal artifacts, participant variability, analytic flexibility, and reverse inference and quantify uncertainty where defensible. Separate random variation, systematic error, model uncertainty, missingness, and uncertainty caused by limited coverage.

### RQ-287. What constitutes validation?

Use the relevant checks in decoding or predictive accuracy does not alone explain neural mechanism or subjective experience. Validation must target the intended claim and use data or checks not merely recycled from model construction; state the scope and limits of each check.

### RQ-288. How should negative results be handled?

Preserve null, failed, and contradictory findings with the same provenance as positive results. Explain whether they challenge the hypothesis, reveal a method limitation, or leave the question unresolved.

### RQ-289. What is required for reproducibility?

Retain neural recording, imaging, perturbation, computational models, and statistical inference, plus code, dependencies, configuration, random seeds where applicable, protocols, logs, and outputs. State which parts can be rerun and which depend on unavailable physical or contextual conditions.

### RQ-290. When is a reproduction independent?

Independence requires meaningful separation of personnel, implementation, data handling, or analytic decisions appropriate to the claim. A replay by the original pipeline is useful but is not automatically independent.

### RQ-291. How can counterexamples be sought?

Search boundary conditions, unusual cases, alternative settings, and known failure modes for neurons, circuits, brain regions, behavior, participants, and neural recordings. Verify a candidate against the exact assumptions before treating it as a refutation.

### RQ-292. What is needed for a causal claim?

A causal conclusion needs a defensible identification strategy, temporal ordering, and assumptions appropriate to preprocessing validation, motion/artifact controls, replication, preregistered contrasts, and independent cohorts. Prediction, correlation, or model explanation alone is insufficient.

### RQ-293. How should models be documented?

Document model purpose, inputs, outputs, assumptions, calibration, training or fitting data, version, intended domain, and known failure modes. Compare model outputs with observed electrophysiology, imaging signals, behavioral measures, and temporal responses without conflating them.

### RQ-294. How should a benchmark be designed?

Build a benchmark around representative tasks, trusted reference outcomes, baselines, held-out cases, and predeclared metrics. Include edge cases and report sample size, uncertainty, and coverage.

### RQ-295. What is an appropriate role for AI?

AI may help organize neurons, circuits, brain regions, behavior, participants, and neural recordings, propose hypotheses, draft analysis plans, or identify candidate methods. A qualified researcher must verify sources, calculations, permissions, and interpretations before accepting a claim.

### RQ-296. What should an evidence record contain?

Link the claim to neural recording, imaging, perturbation, computational models, and statistical inference, the method, assumptions, execution record, results, checks, uncertainty, and reviewer decisions. A digest detects byte changes relative to a recorded digest; it does not prove truth.

### RQ-297. Which governance requirements apply?

Apply informed consent, privacy, incidental findings, and careful communication of neurotechnology limits. Identify accountable owners, permitted uses, approvals, retention, access controls, conflict disclosures, and escalation procedures before collecting or processing restricted data.

### RQ-298. How can disciplines be combined safely?

When combining neurons, circuits, brain regions, behavior, participants, and neural recordings with another field, define explicit mappings, units, identifiers, and assumptions. Keep incompatible semantics visible and require domain-expert review of the translation.

### RQ-299. What are common failure modes?

Watch for participant cohort, task, acquisition protocol, scanner/device, preprocessing, and analysis version. Also test missing data, invalid units, selection effects, data leakage, unrecorded transformations, and conclusions broader than the study design supports.

### RQ-300. How should conclusions be written?

State the result only within the observed domain and assumptions. Distinguish measured findings, model-based inferences, bounded computations, formal proofs, and unresolved hypotheses; identify the next discriminating test.


## Agriculture and food systems

### RQ-301. How should a research question be framed?

Frame it as a testable question about farms, fields, soils, crops, varieties, weather, inputs, and management practices. Specify the population or system, conditions, outcome, time/space scope, and what observation would count against the proposed explanation.

### RQ-302. Which entities should be represented?

Represent the relevant farms, fields, soils, crops, varieties, weather, inputs, and management practices. Give each entity a stable identifier and distinguish observed entities from inferred constructs, aggregates, and model-only objects.

### RQ-303. Which measurements matter?

Prioritize soil properties, crop yields, weather observations, irrigation, and input records. For each quantity record its operational definition, unit or scale, instrument or derivation, sampling frequency, and known detection limits.

### RQ-304. How should units and scales be handled?

Preserve native units and scales for soil properties, crop yields, weather observations, irrigation, and input records; document every conversion and coordinate/time convention. Reject comparisons that are dimensionally or semantically incompatible.

### RQ-305. What belongs in the source register?

Record field trials, soil analysis, crop models, remote sensing, and farm-level economic analysis. Include source identity, version, access date where relevant, license or permission, transformations, and the exact link from each claim to its supporting artifact.

### RQ-306. How should a study design be chosen?

Choose among replicated plots, local calibration, season comparisons, soil sampling protocols, and grower review based on the question, feasible observations, assumptions, and ethical constraints. State why the design can discriminate among competing explanations.

### RQ-307. What controls or comparators are needed?

Use controls appropriate to results from one farm, crop, or season should not be generalized without local validation. Define them before analysis, explain what each control detects, and report deviations rather than quietly excluding inconvenient outcomes.

### RQ-308. How should a method be selected?

Start with replicated plots, local calibration, season comparisons, soil sampling protocols, and grower review. Compare at least one credible alternative and document assumptions, resource needs, expected failure modes, and the kind of conclusion each method can support.

### RQ-309. Which assumptions must be explicit?

State assumptions about farms, fields, soils, crops, varieties, weather, inputs, and management practices, measurement, sampling, boundary conditions, and model structure. Separate empirical assumptions from mathematical definitions and operational choices.

### RQ-310. What are likely confounders or nuisance factors?

Investigate weather variability, soil heterogeneity, management differences, and measurement coverage. Draw a causal or dependency diagram where useful, identify variables that influence both exposure and outcome, and explain which can or cannot be measured or controlled.

### RQ-311. How should uncertainty be reported?

Describe weather variability, soil heterogeneity, management differences, and measurement coverage and quantify uncertainty where defensible. Separate random variation, systematic error, model uncertainty, missingness, and uncertainty caused by limited coverage.

### RQ-312. What constitutes validation?

Use the relevant checks in results from one farm, crop, or season should not be generalized without local validation. Validation must target the intended claim and use data or checks not merely recycled from model construction; state the scope and limits of each check.

### RQ-313. How should negative results be handled?

Preserve null, failed, and contradictory findings with the same provenance as positive results. Explain whether they challenge the hypothesis, reveal a method limitation, or leave the question unresolved.

### RQ-314. What is required for reproducibility?

Retain field trials, soil analysis, crop models, remote sensing, and farm-level economic analysis, plus code, dependencies, configuration, random seeds where applicable, protocols, logs, and outputs. State which parts can be rerun and which depend on unavailable physical or contextual conditions.

### RQ-315. When is a reproduction independent?

Independence requires meaningful separation of personnel, implementation, data handling, or analytic decisions appropriate to the claim. A replay by the original pipeline is useful but is not automatically independent.

### RQ-316. How can counterexamples be sought?

Search boundary conditions, unusual cases, alternative settings, and known failure modes for farms, fields, soils, crops, varieties, weather, inputs, and management practices. Verify a candidate against the exact assumptions before treating it as a refutation.

### RQ-317. What is needed for a causal claim?

A causal conclusion needs a defensible identification strategy, temporal ordering, and assumptions appropriate to replicated plots, local calibration, season comparisons, soil sampling protocols, and grower review. Prediction, correlation, or model explanation alone is insufficient.

### RQ-318. How should models be documented?

Document model purpose, inputs, outputs, assumptions, calibration, training or fitting data, version, intended domain, and known failure modes. Compare model outputs with observed soil properties, crop yields, weather observations, irrigation, and input records without conflating them.

### RQ-319. How should a benchmark be designed?

Build a benchmark around representative tasks, trusted reference outcomes, baselines, held-out cases, and predeclared metrics. Include edge cases and report sample size, uncertainty, and coverage.

### RQ-320. What is an appropriate role for AI?

AI may help organize farms, fields, soils, crops, varieties, weather, inputs, and management practices, propose hypotheses, draft analysis plans, or identify candidate methods. A qualified researcher must verify sources, calculations, permissions, and interpretations before accepting a claim.

### RQ-321. What should an evidence record contain?

Link the claim to field trials, soil analysis, crop models, remote sensing, and farm-level economic analysis, the method, assumptions, execution record, results, checks, uncertainty, and reviewer decisions. A digest detects byte changes relative to a recorded digest; it does not prove truth.

### RQ-322. Which governance requirements apply?

Apply food safety, worker safety, environmental effects, and grower data rights. Identify accountable owners, permitted uses, approvals, retention, access controls, conflict disclosures, and escalation procedures before collecting or processing restricted data.

### RQ-323. How can disciplines be combined safely?

When combining farms, fields, soils, crops, varieties, weather, inputs, and management practices with another field, define explicit mappings, units, identifiers, and assumptions. Keep incompatible semantics visible and require domain-expert review of the translation.

### RQ-324. What are common failure modes?

Watch for field, sampling depth, crop variety, planting date, season, weather station, and practice history. Also test missing data, invalid units, selection effects, data leakage, unrecorded transformations, and conclusions broader than the study design supports.

### RQ-325. How should conclusions be written?

State the result only within the observed domain and assumptions. Distinguish measured findings, model-based inferences, bounded computations, formal proofs, and unresolved hypotheses; identify the next discriminating test.


## Engineering systems

### RQ-326. How should a research question be framed?

Frame it as a testable question about requirements, components, interfaces, loads, controls, operators, and operating environments. Specify the population or system, conditions, outcome, time/space scope, and what observation would count against the proposed explanation.

### RQ-327. Which entities should be represented?

Represent the relevant requirements, components, interfaces, loads, controls, operators, and operating environments. Give each entity a stable identifier and distinguish observed entities from inferred constructs, aggregates, and model-only objects.

### RQ-328. Which measurements matter?

Prioritize tolerances, loads, stress, reliability, sensor outputs, and acceptance-test results. For each quantity record its operational definition, unit or scale, instrument or derivation, sampling frequency, and known detection limits.

### RQ-329. How should units and scales be handled?

Preserve native units and scales for tolerances, loads, stress, reliability, sensor outputs, and acceptance-test results; document every conversion and coordinate/time convention. Reject comparisons that are dimensionally or semantically incompatible.

### RQ-330. What belongs in the source register?

Record requirements analysis, simulation, design of experiments, physical testing, and reliability analysis. Include source identity, version, access date where relevant, license or permission, transformations, and the exact link from each claim to its supporting artifact.

### RQ-331. How should a study design be chosen?

Choose among traceable requirements, calibrated tests, independent review, safety factors, and failure-mode analysis based on the question, feasible observations, assumptions, and ethical constraints. State why the design can discriminate among competing explanations.

### RQ-332. What controls or comparators are needed?

Use controls appropriate to a model passing a test case does not establish safe operation across the full envelope. Define them before analysis, explain what each control detects, and report deviations rather than quietly excluding inconvenient outcomes.

### RQ-333. How should a method be selected?

Start with traceable requirements, calibrated tests, independent review, safety factors, and failure-mode analysis. Compare at least one credible alternative and document assumptions, resource needs, expected failure modes, and the kind of conclusion each method can support.

### RQ-334. Which assumptions must be explicit?

State assumptions about requirements, components, interfaces, loads, controls, operators, and operating environments, measurement, sampling, boundary conditions, and model structure. Separate empirical assumptions from mathematical definitions and operational choices.

### RQ-335. What are likely confounders or nuisance factors?

Investigate manufacturing variation, load uncertainty, aging, environment, and model fidelity. Draw a causal or dependency diagram where useful, identify variables that influence both exposure and outcome, and explain which can or cannot be measured or controlled.

### RQ-336. How should uncertainty be reported?

Describe manufacturing variation, load uncertainty, aging, environment, and model fidelity and quantify uncertainty where defensible. Separate random variation, systematic error, model uncertainty, missingness, and uncertainty caused by limited coverage.

### RQ-337. What constitutes validation?

Use the relevant checks in a model passing a test case does not establish safe operation across the full envelope. Validation must target the intended claim and use data or checks not merely recycled from model construction; state the scope and limits of each check.

### RQ-338. How should negative results be handled?

Preserve null, failed, and contradictory findings with the same provenance as positive results. Explain whether they challenge the hypothesis, reveal a method limitation, or leave the question unresolved.

### RQ-339. What is required for reproducibility?

Retain requirements analysis, simulation, design of experiments, physical testing, and reliability analysis, plus code, dependencies, configuration, random seeds where applicable, protocols, logs, and outputs. State which parts can be rerun and which depend on unavailable physical or contextual conditions.

### RQ-340. When is a reproduction independent?

Independence requires meaningful separation of personnel, implementation, data handling, or analytic decisions appropriate to the claim. A replay by the original pipeline is useful but is not automatically independent.

### RQ-341. How can counterexamples be sought?

Search boundary conditions, unusual cases, alternative settings, and known failure modes for requirements, components, interfaces, loads, controls, operators, and operating environments. Verify a candidate against the exact assumptions before treating it as a refutation.

### RQ-342. What is needed for a causal claim?

A causal conclusion needs a defensible identification strategy, temporal ordering, and assumptions appropriate to traceable requirements, calibrated tests, independent review, safety factors, and failure-mode analysis. Prediction, correlation, or model explanation alone is insufficient.

### RQ-343. How should models be documented?

Document model purpose, inputs, outputs, assumptions, calibration, training or fitting data, version, intended domain, and known failure modes. Compare model outputs with observed tolerances, loads, stress, reliability, sensor outputs, and acceptance-test results without conflating them.

### RQ-344. How should a benchmark be designed?

Build a benchmark around representative tasks, trusted reference outcomes, baselines, held-out cases, and predeclared metrics. Include edge cases and report sample size, uncertainty, and coverage.

### RQ-345. What is an appropriate role for AI?

AI may help organize requirements, components, interfaces, loads, controls, operators, and operating environments, propose hypotheses, draft analysis plans, or identify candidate methods. A qualified researcher must verify sources, calculations, permissions, and interpretations before accepting a claim.

### RQ-346. What should an evidence record contain?

Link the claim to requirements analysis, simulation, design of experiments, physical testing, and reliability analysis, the method, assumptions, execution record, results, checks, uncertainty, and reviewer decisions. A digest detects byte changes relative to a recorded digest; it does not prove truth.

### RQ-347. Which governance requirements apply?

Apply engineering codes, safety cases, operator protection, and lifecycle risk management. Identify accountable owners, permitted uses, approvals, retention, access controls, conflict disclosures, and escalation procedures before collecting or processing restricted data.

### RQ-348. How can disciplines be combined safely?

When combining requirements, components, interfaces, loads, controls, operators, and operating environments with another field, define explicit mappings, units, identifiers, and assumptions. Keep incompatible semantics visible and require domain-expert review of the translation.

### RQ-349. What are common failure modes?

Watch for design revision, requirements baseline, component identifiers, test setup, instrumentation, and results. Also test missing data, invalid units, selection effects, data leakage, unrecorded transformations, and conclusions broader than the study design supports.

### RQ-350. How should conclusions be written?

State the result only within the observed domain and assumptions. Distinguish measured findings, model-based inferences, bounded computations, formal proofs, and unresolved hypotheses; identify the next discriminating test.


## Manufacturing and industrial systems

### RQ-351. How should a research question be framed?

Frame it as a testable question about machines, processes, production lots, work cells, operators, and quality characteristics. Specify the population or system, conditions, outcome, time/space scope, and what observation would count against the proposed explanation.

### RQ-352. Which entities should be represented?

Represent the relevant machines, processes, production lots, work cells, operators, and quality characteristics. Give each entity a stable identifier and distinguish observed entities from inferred constructs, aggregates, and model-only objects.

### RQ-353. Which measurements matter?

Prioritize cycle time, yield, defect rates, process capability, downtime, and inspection results. For each quantity record its operational definition, unit or scale, instrument or derivation, sampling frequency, and known detection limits.

### RQ-354. How should units and scales be handled?

Preserve native units and scales for cycle time, yield, defect rates, process capability, downtime, and inspection results; document every conversion and coordinate/time convention. Reject comparisons that are dimensionally or semantically incompatible.

### RQ-355. What belongs in the source register?

Record statistical process control, discrete-event simulation, optimization, metrology, and controlled trials. Include source identity, version, access date where relevant, license or permission, transformations, and the exact link from each claim to its supporting artifact.

### RQ-356. How should a study design be chosen?

Choose among gauge studies, lot traceability, baseline comparisons, acceptance sampling, and physical validation based on the question, feasible observations, assumptions, and ethical constraints. State why the design can discriminate among competing explanations.

### RQ-357. What controls or comparators are needed?

Use controls appropriate to digital-twin predictions do not automatically establish actual production capability. Define them before analysis, explain what each control detects, and report deviations rather than quietly excluding inconvenient outcomes.

### RQ-358. How should a method be selected?

Start with gauge studies, lot traceability, baseline comparisons, acceptance sampling, and physical validation. Compare at least one credible alternative and document assumptions, resource needs, expected failure modes, and the kind of conclusion each method can support.

### RQ-359. Which assumptions must be explicit?

State assumptions about machines, processes, production lots, work cells, operators, and quality characteristics, measurement, sampling, boundary conditions, and model structure. Separate empirical assumptions from mathematical definitions and operational choices.

### RQ-360. What are likely confounders or nuisance factors?

Investigate supplier variation, drift, maintenance, operator effects, and rare failure modes. Draw a causal or dependency diagram where useful, identify variables that influence both exposure and outcome, and explain which can or cannot be measured or controlled.

### RQ-361. How should uncertainty be reported?

Describe supplier variation, drift, maintenance, operator effects, and rare failure modes and quantify uncertainty where defensible. Separate random variation, systematic error, model uncertainty, missingness, and uncertainty caused by limited coverage.

### RQ-362. What constitutes validation?

Use the relevant checks in digital-twin predictions do not automatically establish actual production capability. Validation must target the intended claim and use data or checks not merely recycled from model construction; state the scope and limits of each check.

### RQ-363. How should negative results be handled?

Preserve null, failed, and contradictory findings with the same provenance as positive results. Explain whether they challenge the hypothesis, reveal a method limitation, or leave the question unresolved.

### RQ-364. What is required for reproducibility?

Retain statistical process control, discrete-event simulation, optimization, metrology, and controlled trials, plus code, dependencies, configuration, random seeds where applicable, protocols, logs, and outputs. State which parts can be rerun and which depend on unavailable physical or contextual conditions.

### RQ-365. When is a reproduction independent?

Independence requires meaningful separation of personnel, implementation, data handling, or analytic decisions appropriate to the claim. A replay by the original pipeline is useful but is not automatically independent.

### RQ-366. How can counterexamples be sought?

Search boundary conditions, unusual cases, alternative settings, and known failure modes for machines, processes, production lots, work cells, operators, and quality characteristics. Verify a candidate against the exact assumptions before treating it as a refutation.

### RQ-367. What is needed for a causal claim?

A causal conclusion needs a defensible identification strategy, temporal ordering, and assumptions appropriate to gauge studies, lot traceability, baseline comparisons, acceptance sampling, and physical validation. Prediction, correlation, or model explanation alone is insufficient.

### RQ-368. How should models be documented?

Document model purpose, inputs, outputs, assumptions, calibration, training or fitting data, version, intended domain, and known failure modes. Compare model outputs with observed cycle time, yield, defect rates, process capability, downtime, and inspection results without conflating them.

### RQ-369. How should a benchmark be designed?

Build a benchmark around representative tasks, trusted reference outcomes, baselines, held-out cases, and predeclared metrics. Include edge cases and report sample size, uncertainty, and coverage.

### RQ-370. What is an appropriate role for AI?

AI may help organize machines, processes, production lots, work cells, operators, and quality characteristics, propose hypotheses, draft analysis plans, or identify candidate methods. A qualified researcher must verify sources, calculations, permissions, and interpretations before accepting a claim.

### RQ-371. What should an evidence record contain?

Link the claim to statistical process control, discrete-event simulation, optimization, metrology, and controlled trials, the method, assumptions, execution record, results, checks, uncertainty, and reviewer decisions. A digest detects byte changes relative to a recorded digest; it does not prove truth.

### RQ-372. Which governance requirements apply?

Apply worker safety, labor impacts, quality obligations, and operational cybersecurity. Identify accountable owners, permitted uses, approvals, retention, access controls, conflict disclosures, and escalation procedures before collecting or processing restricted data.

### RQ-373. How can disciplines be combined safely?

When combining machines, processes, production lots, work cells, operators, and quality characteristics with another field, define explicit mappings, units, identifiers, and assumptions. Keep incompatible semantics visible and require domain-expert review of the translation.

### RQ-374. What are common failure modes?

Watch for BOM/CAD revision, machine state, lot, recipe, shift, sensor calibration, and inspection record. Also test missing data, invalid units, selection effects, data leakage, unrecorded transformations, and conclusions broader than the study design supports.

### RQ-375. How should conclusions be written?

State the result only within the observed domain and assumptions. Distinguish measured findings, model-based inferences, bounded computations, formal proofs, and unresolved hypotheses; identify the next discriminating test.


## Robotics and autonomous systems

### RQ-376. How should a research question be framed?

Frame it as a testable question about robots, sensors, actuators, maps, tasks, environments, and human collaborators. Specify the population or system, conditions, outcome, time/space scope, and what observation would count against the proposed explanation.

### RQ-377. Which entities should be represented?

Represent the relevant robots, sensors, actuators, maps, tasks, environments, and human collaborators. Give each entity a stable identifier and distinguish observed entities from inferred constructs, aggregates, and model-only objects.

### RQ-378. Which measurements matter?

Prioritize pose error, latency, task success, collision events, energy use, and perception confidence. For each quantity record its operational definition, unit or scale, instrument or derivation, sampling frequency, and known detection limits.

### RQ-379. How should units and scales be handled?

Preserve native units and scales for pose error, latency, task success, collision events, energy use, and perception confidence; document every conversion and coordinate/time convention. Reject comparisons that are dimensionally or semantically incompatible.

### RQ-380. What belongs in the source register?

Record simulation, hardware-in-loop testing, control theory, perception benchmarks, and field trials. Include source identity, version, access date where relevant, license or permission, transformations, and the exact link from each claim to its supporting artifact.

### RQ-381. How should a study design be chosen?

Choose among scenario coverage, safety interlocks, independent ground truth, fault injection, and hardware testing based on the question, feasible observations, assumptions, and ethical constraints. State why the design can discriminate among competing explanations.

### RQ-382. What controls or comparators are needed?

Use controls appropriate to simulator performance does not guarantee real-world safety or generalization. Define them before analysis, explain what each control detects, and report deviations rather than quietly excluding inconvenient outcomes.

### RQ-383. How should a method be selected?

Start with scenario coverage, safety interlocks, independent ground truth, fault injection, and hardware testing. Compare at least one credible alternative and document assumptions, resource needs, expected failure modes, and the kind of conclusion each method can support.

### RQ-384. Which assumptions must be explicit?

State assumptions about robots, sensors, actuators, maps, tasks, environments, and human collaborators, measurement, sampling, boundary conditions, and model structure. Separate empirical assumptions from mathematical definitions and operational choices.

### RQ-385. What are likely confounders or nuisance factors?

Investigate sensor noise, domain shift, communication loss, dynamic obstacles, and actuator faults. Draw a causal or dependency diagram where useful, identify variables that influence both exposure and outcome, and explain which can or cannot be measured or controlled.

### RQ-386. How should uncertainty be reported?

Describe sensor noise, domain shift, communication loss, dynamic obstacles, and actuator faults and quantify uncertainty where defensible. Separate random variation, systematic error, model uncertainty, missingness, and uncertainty caused by limited coverage.

### RQ-387. What constitutes validation?

Use the relevant checks in simulator performance does not guarantee real-world safety or generalization. Validation must target the intended claim and use data or checks not merely recycled from model construction; state the scope and limits of each check.

### RQ-388. How should negative results be handled?

Preserve null, failed, and contradictory findings with the same provenance as positive results. Explain whether they challenge the hypothesis, reveal a method limitation, or leave the question unresolved.

### RQ-389. What is required for reproducibility?

Retain simulation, hardware-in-loop testing, control theory, perception benchmarks, and field trials, plus code, dependencies, configuration, random seeds where applicable, protocols, logs, and outputs. State which parts can be rerun and which depend on unavailable physical or contextual conditions.

### RQ-390. When is a reproduction independent?

Independence requires meaningful separation of personnel, implementation, data handling, or analytic decisions appropriate to the claim. A replay by the original pipeline is useful but is not automatically independent.

### RQ-391. How can counterexamples be sought?

Search boundary conditions, unusual cases, alternative settings, and known failure modes for robots, sensors, actuators, maps, tasks, environments, and human collaborators. Verify a candidate against the exact assumptions before treating it as a refutation.

### RQ-392. What is needed for a causal claim?

A causal conclusion needs a defensible identification strategy, temporal ordering, and assumptions appropriate to scenario coverage, safety interlocks, independent ground truth, fault injection, and hardware testing. Prediction, correlation, or model explanation alone is insufficient.

### RQ-393. How should models be documented?

Document model purpose, inputs, outputs, assumptions, calibration, training or fitting data, version, intended domain, and known failure modes. Compare model outputs with observed pose error, latency, task success, collision events, energy use, and perception confidence without conflating them.

### RQ-394. How should a benchmark be designed?

Build a benchmark around representative tasks, trusted reference outcomes, baselines, held-out cases, and predeclared metrics. Include edge cases and report sample size, uncertainty, and coverage.

### RQ-395. What is an appropriate role for AI?

AI may help organize robots, sensors, actuators, maps, tasks, environments, and human collaborators, propose hypotheses, draft analysis plans, or identify candidate methods. A qualified researcher must verify sources, calculations, permissions, and interpretations before accepting a claim.

### RQ-396. What should an evidence record contain?

Link the claim to simulation, hardware-in-loop testing, control theory, perception benchmarks, and field trials, the method, assumptions, execution record, results, checks, uncertainty, and reviewer decisions. A digest detects byte changes relative to a recorded digest; it does not prove truth.

### RQ-397. Which governance requirements apply?

Apply human oversight, physical safety, privacy, and fail-safe behavior. Identify accountable owners, permitted uses, approvals, retention, access controls, conflict disclosures, and escalation procedures before collecting or processing restricted data.

### RQ-398. How can disciplines be combined safely?

When combining robots, sensors, actuators, maps, tasks, environments, and human collaborators with another field, define explicit mappings, units, identifiers, and assumptions. Keep incompatible semantics visible and require domain-expert review of the translation.

### RQ-399. What are common failure modes?

Watch for hardware revision, firmware, sensor calibration, map, software build, scenario, and safety configuration. Also test missing data, invalid units, selection effects, data leakage, unrecorded transformations, and conclusions broader than the study design supports.

### RQ-400. How should conclusions be written?

State the result only within the observed domain and assumptions. Distinguish measured findings, model-based inferences, bounded computations, formal proofs, and unresolved hypotheses; identify the next discriminating test.


## Energy systems

### RQ-401. How should a research question be framed?

Frame it as a testable question about generators, storage, grids, loads, fuels, converters, and control systems. Specify the population or system, conditions, outcome, time/space scope, and what observation would count against the proposed explanation.

### RQ-402. Which entities should be represented?

Represent the relevant generators, storage, grids, loads, fuels, converters, and control systems. Give each entity a stable identifier and distinguish observed entities from inferred constructs, aggregates, and model-only objects.

### RQ-403. Which measurements matter?

Prioritize power, energy, efficiency, emissions, frequency, voltage, and reliability indicators. For each quantity record its operational definition, unit or scale, instrument or derivation, sampling frequency, and known detection limits.

### RQ-404. How should units and scales be handled?

Preserve native units and scales for power, energy, efficiency, emissions, frequency, voltage, and reliability indicators; document every conversion and coordinate/time convention. Reject comparisons that are dimensionally or semantically incompatible.

### RQ-405. What belongs in the source register?

Record power-flow analysis, dispatch optimization, degradation modeling, field measurement, and scenario analysis. Include source identity, version, access date where relevant, license or permission, transformations, and the exact link from each claim to its supporting artifact.

### RQ-406. How should a study design be chosen?

Choose among meter calibration, operational constraints, baseline periods, stress tests, and independent system data based on the question, feasible observations, assumptions, and ethical constraints. State why the design can discriminate among competing explanations.

### RQ-407. What controls or comparators are needed?

Use controls appropriate to an optimized dispatch model does not prove actual grid feasibility under all contingencies. Define them before analysis, explain what each control detects, and report deviations rather than quietly excluding inconvenient outcomes.

### RQ-408. How should a method be selected?

Start with meter calibration, operational constraints, baseline periods, stress tests, and independent system data. Compare at least one credible alternative and document assumptions, resource needs, expected failure modes, and the kind of conclusion each method can support.

### RQ-409. Which assumptions must be explicit?

State assumptions about generators, storage, grids, loads, fuels, converters, and control systems, measurement, sampling, boundary conditions, and model structure. Separate empirical assumptions from mathematical definitions and operational choices.

### RQ-410. What are likely confounders or nuisance factors?

Investigate demand uncertainty, weather, outages, degradation, and market behavior. Draw a causal or dependency diagram where useful, identify variables that influence both exposure and outcome, and explain which can or cannot be measured or controlled.

### RQ-411. How should uncertainty be reported?

Describe demand uncertainty, weather, outages, degradation, and market behavior and quantify uncertainty where defensible. Separate random variation, systematic error, model uncertainty, missingness, and uncertainty caused by limited coverage.

### RQ-412. What constitutes validation?

Use the relevant checks in an optimized dispatch model does not prove actual grid feasibility under all contingencies. Validation must target the intended claim and use data or checks not merely recycled from model construction; state the scope and limits of each check.

### RQ-413. How should negative results be handled?

Preserve null, failed, and contradictory findings with the same provenance as positive results. Explain whether they challenge the hypothesis, reveal a method limitation, or leave the question unresolved.

### RQ-414. What is required for reproducibility?

Retain power-flow analysis, dispatch optimization, degradation modeling, field measurement, and scenario analysis, plus code, dependencies, configuration, random seeds where applicable, protocols, logs, and outputs. State which parts can be rerun and which depend on unavailable physical or contextual conditions.

### RQ-415. When is a reproduction independent?

Independence requires meaningful separation of personnel, implementation, data handling, or analytic decisions appropriate to the claim. A replay by the original pipeline is useful but is not automatically independent.

### RQ-416. How can counterexamples be sought?

Search boundary conditions, unusual cases, alternative settings, and known failure modes for generators, storage, grids, loads, fuels, converters, and control systems. Verify a candidate against the exact assumptions before treating it as a refutation.

### RQ-417. What is needed for a causal claim?

A causal conclusion needs a defensible identification strategy, temporal ordering, and assumptions appropriate to meter calibration, operational constraints, baseline periods, stress tests, and independent system data. Prediction, correlation, or model explanation alone is insufficient.

### RQ-418. How should models be documented?

Document model purpose, inputs, outputs, assumptions, calibration, training or fitting data, version, intended domain, and known failure modes. Compare model outputs with observed power, energy, efficiency, emissions, frequency, voltage, and reliability indicators without conflating them.

### RQ-419. How should a benchmark be designed?

Build a benchmark around representative tasks, trusted reference outcomes, baselines, held-out cases, and predeclared metrics. Include edge cases and report sample size, uncertainty, and coverage.

### RQ-420. What is an appropriate role for AI?

AI may help organize generators, storage, grids, loads, fuels, converters, and control systems, propose hypotheses, draft analysis plans, or identify candidate methods. A qualified researcher must verify sources, calculations, permissions, and interpretations before accepting a claim.

### RQ-421. What should an evidence record contain?

Link the claim to power-flow analysis, dispatch optimization, degradation modeling, field measurement, and scenario analysis, the method, assumptions, execution record, results, checks, uncertainty, and reviewer decisions. A digest detects byte changes relative to a recorded digest; it does not prove truth.

### RQ-422. Which governance requirements apply?

Apply critical-infrastructure security, affordability, environmental justice, and safety. Identify accountable owners, permitted uses, approvals, retention, access controls, conflict disclosures, and escalation procedures before collecting or processing restricted data.

### RQ-423. How can disciplines be combined safely?

When combining generators, storage, grids, loads, fuels, converters, and control systems with another field, define explicit mappings, units, identifiers, and assumptions. Keep incompatible semantics visible and require domain-expert review of the translation.

### RQ-424. What are common failure modes?

Watch for asset identifiers, topology, time interval, telemetry source, model assumptions, and operating state. Also test missing data, invalid units, selection effects, data leakage, unrecorded transformations, and conclusions broader than the study design supports.

### RQ-425. How should conclusions be written?

State the result only within the observed domain and assumptions. Distinguish measured findings, model-based inferences, bounded computations, formal proofs, and unresolved hypotheses; identify the next discriminating test.


## Economics and finance research

### RQ-426. How should a research question be framed?

Frame it as a testable question about agents, households, firms, markets, policies, incentives, and transactions. Specify the population or system, conditions, outcome, time/space scope, and what observation would count against the proposed explanation.

### RQ-427. Which entities should be represented?

Represent the relevant agents, households, firms, markets, policies, incentives, and transactions. Give each entity a stable identifier and distinguish observed entities from inferred constructs, aggregates, and model-only objects.

### RQ-428. Which measurements matter?

Prioritize prices, quantities, income, employment, returns, and survey or administrative indicators. For each quantity record its operational definition, unit or scale, instrument or derivation, sampling frequency, and known detection limits.

### RQ-429. How should units and scales be handled?

Preserve native units and scales for prices, quantities, income, employment, returns, and survey or administrative indicators; document every conversion and coordinate/time convention. Reject comparisons that are dimensionally or semantically incompatible.

### RQ-430. What belongs in the source register?

Record econometrics, causal inference, experiments, structural models, and sensitivity analysis. Include source identity, version, access date where relevant, license or permission, transformations, and the exact link from each claim to its supporting artifact.

### RQ-431. How should a study design be chosen?

Choose among identification checks, robustness, alternative specifications, data provenance, and out-of-sample evaluation based on the question, feasible observations, assumptions, and ethical constraints. State why the design can discriminate among competing explanations.

### RQ-432. What controls or comparators are needed?

Use controls appropriate to observational association is not a causal effect without a defensible identification strategy. Define them before analysis, explain what each control detects, and report deviations rather than quietly excluding inconvenient outcomes.

### RQ-433. How should a method be selected?

Start with identification checks, robustness, alternative specifications, data provenance, and out-of-sample evaluation. Compare at least one credible alternative and document assumptions, resource needs, expected failure modes, and the kind of conclusion each method can support.

### RQ-434. Which assumptions must be explicit?

State assumptions about agents, households, firms, markets, policies, incentives, and transactions, measurement, sampling, boundary conditions, and model structure. Separate empirical assumptions from mathematical definitions and operational choices.

### RQ-435. What are likely confounders or nuisance factors?

Investigate selection, omitted variables, measurement error, structural breaks, and model uncertainty. Draw a causal or dependency diagram where useful, identify variables that influence both exposure and outcome, and explain which can or cannot be measured or controlled.

### RQ-436. How should uncertainty be reported?

Describe selection, omitted variables, measurement error, structural breaks, and model uncertainty and quantify uncertainty where defensible. Separate random variation, systematic error, model uncertainty, missingness, and uncertainty caused by limited coverage.

### RQ-437. What constitutes validation?

Use the relevant checks in observational association is not a causal effect without a defensible identification strategy. Validation must target the intended claim and use data or checks not merely recycled from model construction; state the scope and limits of each check.

### RQ-438. How should negative results be handled?

Preserve null, failed, and contradictory findings with the same provenance as positive results. Explain whether they challenge the hypothesis, reveal a method limitation, or leave the question unresolved.

### RQ-439. What is required for reproducibility?

Retain econometrics, causal inference, experiments, structural models, and sensitivity analysis, plus code, dependencies, configuration, random seeds where applicable, protocols, logs, and outputs. State which parts can be rerun and which depend on unavailable physical or contextual conditions.

### RQ-440. When is a reproduction independent?

Independence requires meaningful separation of personnel, implementation, data handling, or analytic decisions appropriate to the claim. A replay by the original pipeline is useful but is not automatically independent.

### RQ-441. How can counterexamples be sought?

Search boundary conditions, unusual cases, alternative settings, and known failure modes for agents, households, firms, markets, policies, incentives, and transactions. Verify a candidate against the exact assumptions before treating it as a refutation.

### RQ-442. What is needed for a causal claim?

A causal conclusion needs a defensible identification strategy, temporal ordering, and assumptions appropriate to identification checks, robustness, alternative specifications, data provenance, and out-of-sample evaluation. Prediction, correlation, or model explanation alone is insufficient.

### RQ-443. How should models be documented?

Document model purpose, inputs, outputs, assumptions, calibration, training or fitting data, version, intended domain, and known failure modes. Compare model outputs with observed prices, quantities, income, employment, returns, and survey or administrative indicators without conflating them.

### RQ-444. How should a benchmark be designed?

Build a benchmark around representative tasks, trusted reference outcomes, baselines, held-out cases, and predeclared metrics. Include edge cases and report sample size, uncertainty, and coverage.

### RQ-445. What is an appropriate role for AI?

AI may help organize agents, households, firms, markets, policies, incentives, and transactions, propose hypotheses, draft analysis plans, or identify candidate methods. A qualified researcher must verify sources, calculations, permissions, and interpretations before accepting a claim.

### RQ-446. What should an evidence record contain?

Link the claim to econometrics, causal inference, experiments, structural models, and sensitivity analysis, the method, assumptions, execution record, results, checks, uncertainty, and reviewer decisions. A digest detects byte changes relative to a recorded digest; it does not prove truth.

### RQ-447. Which governance requirements apply?

Apply confidentiality, conflicts of interest, fair interpretation, and limits on individual-level inference. Identify accountable owners, permitted uses, approvals, retention, access controls, conflict disclosures, and escalation procedures before collecting or processing restricted data.

### RQ-448. How can disciplines be combined safely?

When combining agents, households, firms, markets, policies, incentives, and transactions with another field, define explicit mappings, units, identifiers, and assumptions. Keep incompatible semantics visible and require domain-expert review of the translation.

### RQ-449. What are common failure modes?

Watch for population, time period, data source, variable definitions, sampling, and transformations. Also test missing data, invalid units, selection effects, data leakage, unrecorded transformations, and conclusions broader than the study design supports.

### RQ-450. How should conclusions be written?

State the result only within the observed domain and assumptions. Distinguish measured findings, model-based inferences, bounded computations, formal proofs, and unresolved hypotheses; identify the next discriminating test.


## Social sciences and public policy

### RQ-451. How should a research question be framed?

Frame it as a testable question about people, groups, institutions, policies, social contexts, and outcomes. Specify the population or system, conditions, outcome, time/space scope, and what observation would count against the proposed explanation.

### RQ-452. Which entities should be represented?

Represent the relevant people, groups, institutions, policies, social contexts, and outcomes. Give each entity a stable identifier and distinguish observed entities from inferred constructs, aggregates, and model-only objects.

### RQ-453. Which measurements matter?

Prioritize surveys, interviews, administrative records, behavioral measures, and coded observations. For each quantity record its operational definition, unit or scale, instrument or derivation, sampling frequency, and known detection limits.

### RQ-454. How should units and scales be handled?

Preserve native units and scales for surveys, interviews, administrative records, behavioral measures, and coded observations; document every conversion and coordinate/time convention. Reject comparisons that are dimensionally or semantically incompatible.

### RQ-455. What belongs in the source register?

Record qualitative analysis, surveys, experiments, quasi-experiments, and mixed methods. Include source identity, version, access date where relevant, license or permission, transformations, and the exact link from each claim to its supporting artifact.

### RQ-456. How should a study design be chosen?

Choose among sampling transparency, construct validity, triangulation, reflexivity, and independent coding based on the question, feasible observations, assumptions, and ethical constraints. State why the design can discriminate among competing explanations.

### RQ-457. What controls or comparators are needed?

Use controls appropriate to a finding from one population or context may not transfer to another without justification. Define them before analysis, explain what each control detects, and report deviations rather than quietly excluding inconvenient outcomes.

### RQ-458. How should a method be selected?

Start with sampling transparency, construct validity, triangulation, reflexivity, and independent coding. Compare at least one credible alternative and document assumptions, resource needs, expected failure modes, and the kind of conclusion each method can support.

### RQ-459. Which assumptions must be explicit?

State assumptions about people, groups, institutions, policies, social contexts, and outcomes, measurement, sampling, boundary conditions, and model structure. Separate empirical assumptions from mathematical definitions and operational choices.

### RQ-460. What are likely confounders or nuisance factors?

Investigate nonresponse, social desirability, measurement validity, context, and researcher effects. Draw a causal or dependency diagram where useful, identify variables that influence both exposure and outcome, and explain which can or cannot be measured or controlled.

### RQ-461. How should uncertainty be reported?

Describe nonresponse, social desirability, measurement validity, context, and researcher effects and quantify uncertainty where defensible. Separate random variation, systematic error, model uncertainty, missingness, and uncertainty caused by limited coverage.

### RQ-462. What constitutes validation?

Use the relevant checks in a finding from one population or context may not transfer to another without justification. Validation must target the intended claim and use data or checks not merely recycled from model construction; state the scope and limits of each check.

### RQ-463. How should negative results be handled?

Preserve null, failed, and contradictory findings with the same provenance as positive results. Explain whether they challenge the hypothesis, reveal a method limitation, or leave the question unresolved.

### RQ-464. What is required for reproducibility?

Retain qualitative analysis, surveys, experiments, quasi-experiments, and mixed methods, plus code, dependencies, configuration, random seeds where applicable, protocols, logs, and outputs. State which parts can be rerun and which depend on unavailable physical or contextual conditions.

### RQ-465. When is a reproduction independent?

Independence requires meaningful separation of personnel, implementation, data handling, or analytic decisions appropriate to the claim. A replay by the original pipeline is useful but is not automatically independent.

### RQ-466. How can counterexamples be sought?

Search boundary conditions, unusual cases, alternative settings, and known failure modes for people, groups, institutions, policies, social contexts, and outcomes. Verify a candidate against the exact assumptions before treating it as a refutation.

### RQ-467. What is needed for a causal claim?

A causal conclusion needs a defensible identification strategy, temporal ordering, and assumptions appropriate to sampling transparency, construct validity, triangulation, reflexivity, and independent coding. Prediction, correlation, or model explanation alone is insufficient.

### RQ-468. How should models be documented?

Document model purpose, inputs, outputs, assumptions, calibration, training or fitting data, version, intended domain, and known failure modes. Compare model outputs with observed surveys, interviews, administrative records, behavioral measures, and coded observations without conflating them.

### RQ-469. How should a benchmark be designed?

Build a benchmark around representative tasks, trusted reference outcomes, baselines, held-out cases, and predeclared metrics. Include edge cases and report sample size, uncertainty, and coverage.

### RQ-470. What is an appropriate role for AI?

AI may help organize people, groups, institutions, policies, social contexts, and outcomes, propose hypotheses, draft analysis plans, or identify candidate methods. A qualified researcher must verify sources, calculations, permissions, and interpretations before accepting a claim.

### RQ-471. What should an evidence record contain?

Link the claim to qualitative analysis, surveys, experiments, quasi-experiments, and mixed methods, the method, assumptions, execution record, results, checks, uncertainty, and reviewer decisions. A digest detects byte changes relative to a recorded digest; it does not prove truth.

### RQ-472. Which governance requirements apply?

Apply informed consent, confidentiality, power asymmetries, and community accountability. Identify accountable owners, permitted uses, approvals, retention, access controls, conflict disclosures, and escalation procedures before collecting or processing restricted data.

### RQ-473. How can disciplines be combined safely?

When combining people, groups, institutions, policies, social contexts, and outcomes with another field, define explicit mappings, units, identifiers, and assumptions. Keep incompatible semantics visible and require domain-expert review of the translation.

### RQ-474. What are common failure modes?

Watch for sampling frame, recruitment, instrument, field dates, consent, coding scheme, and analytic decisions. Also test missing data, invalid units, selection effects, data leakage, unrecorded transformations, and conclusions broader than the study design supports.

### RQ-475. How should conclusions be written?

State the result only within the observed domain and assumptions. Distinguish measured findings, model-based inferences, bounded computations, formal proofs, and unresolved hypotheses; identify the next discriminating test.


## Education and learning sciences

### RQ-476. How should a research question be framed?

Frame it as a testable question about learners, instructors, curricula, interventions, classrooms, and learning environments. Specify the population or system, conditions, outcome, time/space scope, and what observation would count against the proposed explanation.

### RQ-477. Which entities should be represented?

Represent the relevant learners, instructors, curricula, interventions, classrooms, and learning environments. Give each entity a stable identifier and distinguish observed entities from inferred constructs, aggregates, and model-only objects.

### RQ-478. Which measurements matter?

Prioritize learning outcomes, assessments, engagement, retention, and longitudinal progress. For each quantity record its operational definition, unit or scale, instrument or derivation, sampling frequency, and known detection limits.

### RQ-479. How should units and scales be handled?

Preserve native units and scales for learning outcomes, assessments, engagement, retention, and longitudinal progress; document every conversion and coordinate/time convention. Reject comparisons that are dimensionally or semantically incompatible.

### RQ-480. What belongs in the source register?

Record learning analytics, randomized or quasi-experimental studies, design research, and qualitative inquiry. Include source identity, version, access date where relevant, license or permission, transformations, and the exact link from each claim to its supporting artifact.

### RQ-481. How should a study design be chosen?

Choose among validated instruments, comparison groups, accessibility checks, longitudinal follow-up, and transparent scoring based on the question, feasible observations, assumptions, and ethical constraints. State why the design can discriminate among competing explanations.

### RQ-482. What controls or comparators are needed?

Use controls appropriate to engagement or tool usage is not equivalent to learning or durable transfer. Define them before analysis, explain what each control detects, and report deviations rather than quietly excluding inconvenient outcomes.

### RQ-483. How should a method be selected?

Start with validated instruments, comparison groups, accessibility checks, longitudinal follow-up, and transparent scoring. Compare at least one credible alternative and document assumptions, resource needs, expected failure modes, and the kind of conclusion each method can support.

### RQ-484. Which assumptions must be explicit?

State assumptions about learners, instructors, curricula, interventions, classrooms, and learning environments, measurement, sampling, boundary conditions, and model structure. Separate empirical assumptions from mathematical definitions and operational choices.

### RQ-485. What are likely confounders or nuisance factors?

Investigate prior knowledge, instructor effects, selection, attrition, and assessment bias. Draw a causal or dependency diagram where useful, identify variables that influence both exposure and outcome, and explain which can or cannot be measured or controlled.

### RQ-486. How should uncertainty be reported?

Describe prior knowledge, instructor effects, selection, attrition, and assessment bias and quantify uncertainty where defensible. Separate random variation, systematic error, model uncertainty, missingness, and uncertainty caused by limited coverage.

### RQ-487. What constitutes validation?

Use the relevant checks in engagement or tool usage is not equivalent to learning or durable transfer. Validation must target the intended claim and use data or checks not merely recycled from model construction; state the scope and limits of each check.

### RQ-488. How should negative results be handled?

Preserve null, failed, and contradictory findings with the same provenance as positive results. Explain whether they challenge the hypothesis, reveal a method limitation, or leave the question unresolved.

### RQ-489. What is required for reproducibility?

Retain learning analytics, randomized or quasi-experimental studies, design research, and qualitative inquiry, plus code, dependencies, configuration, random seeds where applicable, protocols, logs, and outputs. State which parts can be rerun and which depend on unavailable physical or contextual conditions.

### RQ-490. When is a reproduction independent?

Independence requires meaningful separation of personnel, implementation, data handling, or analytic decisions appropriate to the claim. A replay by the original pipeline is useful but is not automatically independent.

### RQ-491. How can counterexamples be sought?

Search boundary conditions, unusual cases, alternative settings, and known failure modes for learners, instructors, curricula, interventions, classrooms, and learning environments. Verify a candidate against the exact assumptions before treating it as a refutation.

### RQ-492. What is needed for a causal claim?

A causal conclusion needs a defensible identification strategy, temporal ordering, and assumptions appropriate to validated instruments, comparison groups, accessibility checks, longitudinal follow-up, and transparent scoring. Prediction, correlation, or model explanation alone is insufficient.

### RQ-493. How should models be documented?

Document model purpose, inputs, outputs, assumptions, calibration, training or fitting data, version, intended domain, and known failure modes. Compare model outputs with observed learning outcomes, assessments, engagement, retention, and longitudinal progress without conflating them.

### RQ-494. How should a benchmark be designed?

Build a benchmark around representative tasks, trusted reference outcomes, baselines, held-out cases, and predeclared metrics. Include edge cases and report sample size, uncertainty, and coverage.

### RQ-495. What is an appropriate role for AI?

AI may help organize learners, instructors, curricula, interventions, classrooms, and learning environments, propose hypotheses, draft analysis plans, or identify candidate methods. A qualified researcher must verify sources, calculations, permissions, and interpretations before accepting a claim.

### RQ-496. What should an evidence record contain?

Link the claim to learning analytics, randomized or quasi-experimental studies, design research, and qualitative inquiry, the method, assumptions, execution record, results, checks, uncertainty, and reviewer decisions. A digest detects byte changes relative to a recorded digest; it does not prove truth.

### RQ-497. Which governance requirements apply?

Apply student privacy, equitable access, accessibility, and non-punitive use of analytics. Identify accountable owners, permitted uses, approvals, retention, access controls, conflict disclosures, and escalation procedures before collecting or processing restricted data.

### RQ-498. How can disciplines be combined safely?

When combining learners, instructors, curricula, interventions, classrooms, and learning environments with another field, define explicit mappings, units, identifiers, and assumptions. Keep incompatible semantics visible and require domain-expert review of the translation.

### RQ-499. What are common failure modes?

Watch for course context, cohort, intervention, instrument version, scoring rubric, and time points. Also test missing data, invalid units, selection effects, data leakage, unrecorded transformations, and conclusions broader than the study design supports.

### RQ-500. How should conclusions be written?

State the result only within the observed domain and assumptions. Distinguish measured findings, model-based inferences, bounded computations, formal proofs, and unresolved hypotheses; identify the next discriminating test.


## Artificial intelligence and machine learning

### RQ-501. How should a research question be framed?

Frame it as a testable question about models, datasets, features, labels, prompts, users, and deployment contexts. Specify the population or system, conditions, outcome, time/space scope, and what observation would count against the proposed explanation.

### RQ-502. Which entities should be represented?

Represent the relevant models, datasets, features, labels, prompts, users, and deployment contexts. Give each entity a stable identifier and distinguish observed entities from inferred constructs, aggregates, and model-only objects.

### RQ-503. Which measurements matter?

Prioritize task metrics, calibration, error slices, latency, resource use, and human outcomes. For each quantity record its operational definition, unit or scale, instrument or derivation, sampling frequency, and known detection limits.

### RQ-504. How should units and scales be handled?

Preserve native units and scales for task metrics, calibration, error slices, latency, resource use, and human outcomes; document every conversion and coordinate/time convention. Reject comparisons that are dimensionally or semantically incompatible.

### RQ-505. What belongs in the source register?

Record train/validation/test protocols, ablations, statistical evaluation, robustness testing, and human studies. Include source identity, version, access date where relevant, license or permission, transformations, and the exact link from each claim to its supporting artifact.

### RQ-506. How should a study design be chosen?

Choose among held-out data, leakage checks, baselines, subgroup analysis, stress tests, and external evaluation based on the question, feasible observations, assumptions, and ethical constraints. State why the design can discriminate among competing explanations.

### RQ-507. What controls or comparators are needed?

Use controls appropriate to benchmark performance does not establish general intelligence, causal understanding, or safe deployment. Define them before analysis, explain what each control detects, and report deviations rather than quietly excluding inconvenient outcomes.

### RQ-508. How should a method be selected?

Start with held-out data, leakage checks, baselines, subgroup analysis, stress tests, and external evaluation. Compare at least one credible alternative and document assumptions, resource needs, expected failure modes, and the kind of conclusion each method can support.

### RQ-509. Which assumptions must be explicit?

State assumptions about models, datasets, features, labels, prompts, users, and deployment contexts, measurement, sampling, boundary conditions, and model structure. Separate empirical assumptions from mathematical definitions and operational choices.

### RQ-510. What are likely confounders or nuisance factors?

Investigate distribution shift, label noise, leakage, stochasticity, and evaluation contamination. Draw a causal or dependency diagram where useful, identify variables that influence both exposure and outcome, and explain which can or cannot be measured or controlled.

### RQ-511. How should uncertainty be reported?

Describe distribution shift, label noise, leakage, stochasticity, and evaluation contamination and quantify uncertainty where defensible. Separate random variation, systematic error, model uncertainty, missingness, and uncertainty caused by limited coverage.

### RQ-512. What constitutes validation?

Use the relevant checks in benchmark performance does not establish general intelligence, causal understanding, or safe deployment. Validation must target the intended claim and use data or checks not merely recycled from model construction; state the scope and limits of each check.

### RQ-513. How should negative results be handled?

Preserve null, failed, and contradictory findings with the same provenance as positive results. Explain whether they challenge the hypothesis, reveal a method limitation, or leave the question unresolved.

### RQ-514. What is required for reproducibility?

Retain train/validation/test protocols, ablations, statistical evaluation, robustness testing, and human studies, plus code, dependencies, configuration, random seeds where applicable, protocols, logs, and outputs. State which parts can be rerun and which depend on unavailable physical or contextual conditions.

### RQ-515. When is a reproduction independent?

Independence requires meaningful separation of personnel, implementation, data handling, or analytic decisions appropriate to the claim. A replay by the original pipeline is useful but is not automatically independent.

### RQ-516. How can counterexamples be sought?

Search boundary conditions, unusual cases, alternative settings, and known failure modes for models, datasets, features, labels, prompts, users, and deployment contexts. Verify a candidate against the exact assumptions before treating it as a refutation.

### RQ-517. What is needed for a causal claim?

A causal conclusion needs a defensible identification strategy, temporal ordering, and assumptions appropriate to held-out data, leakage checks, baselines, subgroup analysis, stress tests, and external evaluation. Prediction, correlation, or model explanation alone is insufficient.

### RQ-518. How should models be documented?

Document model purpose, inputs, outputs, assumptions, calibration, training or fitting data, version, intended domain, and known failure modes. Compare model outputs with observed task metrics, calibration, error slices, latency, resource use, and human outcomes without conflating them.

### RQ-519. How should a benchmark be designed?

Build a benchmark around representative tasks, trusted reference outcomes, baselines, held-out cases, and predeclared metrics. Include edge cases and report sample size, uncertainty, and coverage.

### RQ-520. What is an appropriate role for AI?

AI may help organize models, datasets, features, labels, prompts, users, and deployment contexts, propose hypotheses, draft analysis plans, or identify candidate methods. A qualified researcher must verify sources, calculations, permissions, and interpretations before accepting a claim.

### RQ-521. What should an evidence record contain?

Link the claim to train/validation/test protocols, ablations, statistical evaluation, robustness testing, and human studies, the method, assumptions, execution record, results, checks, uncertainty, and reviewer decisions. A digest detects byte changes relative to a recorded digest; it does not prove truth.

### RQ-522. Which governance requirements apply?

Apply privacy, bias, security, human oversight, transparency, and misuse prevention. Identify accountable owners, permitted uses, approvals, retention, access controls, conflict disclosures, and escalation procedures before collecting or processing restricted data.

### RQ-523. How can disciplines be combined safely?

When combining models, datasets, features, labels, prompts, users, and deployment contexts with another field, define explicit mappings, units, identifiers, and assumptions. Keep incompatible semantics visible and require domain-expert review of the translation.

### RQ-524. What are common failure modes?

Watch for dataset versions, split manifests, code commit, model weights, prompts, seeds, and hardware. Also test missing data, invalid units, selection effects, data leakage, unrecorded transformations, and conclusions broader than the study design supports.

### RQ-525. How should conclusions be written?

State the result only within the observed domain and assumptions. Distinguish measured findings, model-based inferences, bounded computations, formal proofs, and unresolved hypotheses; identify the next discriminating test.

## Cross-domain interpretation rules

1. **Question before method:** define the claim and evidence needed before selecting a tool.
2. **Scope before generalization:** state population, domain, time interval, conditions, and computational bounds.
3. **Evidence before acceptance:** distinguish raw observations, processed data, model outputs, and interpretations.
4. **Exactness before confidence:** a confidence score is not a proof, and numerical agreement is not exact equality.
5. **Independent checks:** use different data, methods, reviewers, or implementations where the claim warrants them.
6. **Provenance before trust:** retain sources, versions, transformations, and decisions; digests alone do not establish authenticity.
7. **Human accountability:** AI-generated material remains a proposal until qualified people review it under explicit criteria.
8. **Negative results matter:** preserve failed, null, and contradictory outcomes.
9. **Domain boundaries matter:** shared schemas must not erase scientific meaning, units, or ethics.
10. **Calibrated conclusions:** do not promote bounded computation, a benchmark score, or a software test into a universal scientific claim.

## Suggested use in IMIA

For each project, select a subset and map each answer to: (a) project decision, (b) evidence artifact, (c) unresolved assumption, (d) verification task, or (e) out-of-scope item. This register can seed a research plan, review checklist, or reproducibility dossier. It is not a software feature unless an implementation and test establish that feature.
