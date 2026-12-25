# Evaluation protocol: IMIA evidence-governed research workflow

**Protocol status:** preregistration template; not yet executed.  
**Study type:** controlled comparative software/workflow evaluation.  
**Primary question:** Does IMIA improve traceability, seeded-error detection, audit reconstruction, and claim-scope discipline relative to a conventional script/notebook workflow?

## 1. Hypotheses

- **H1 (traceability):** IMIA-assisted tasks produce a higher proportion of complete evidence envelopes than baseline tasks.
- **H2 (error detection):** IMIA-assisted tasks detect a higher proportion of seeded provenance, constraint, and result-integrity defects.
- **H3 (auditability):** IMIA reduces median time required by an independent auditor to reconstruct the origin and verification scope of a result.
- **H4 (scope fidelity):** IMIA reduces unsupported promotion of bounded computational findings into target-level claims.
- **H0:** No difference between workflows for the corresponding outcome.

These are hypotheses, not current results.

## 2. Study design

Use a within-subject or randomized parallel-group design. Select one design before data collection and record it in supplementary/preregistration.yaml. If within-subject, counterbalance task order and use equivalent but non-identical task instances to reduce learning effects. Randomize task-to-workflow assignment. Keep assessors blind to workflow identity where feasible.

### Participants

Recruit users with documented experience appropriate to the tasks (e.g., research software, applied mathematics, computational science). Record role and experience using non-identifying categories. Define inclusion/exclusion criteria before recruitment. Obtain institutional ethics review or a written determination that review is not required before collecting human-subject data.

### Task set

Use at least three task classes:
1. **Bounded optimization:** solve a finite integer linear problem with a known optimum.
2. **Evidence reconstruction:** inspect a supplied result package and reconstruct source, inputs, software, method, and checks.
3. **Surrogate-fidelity judgment:** assess whether a finite computation supports a broader target-level claim.

For each class, prepare matched baseline and IMIA task instances. Publish task-generation code and hidden answer keys after the study, subject to security and licensing review.

## 3. Controlled defects

Seed defects into separate evaluation cases. Do not alter production data or participant files without recording the manipulation. Defect categories:
- changed input with stale digest;
- missing source/version locator;
- changed objective or constraint with unchanged narrative;
- deliberately incorrect candidate objective;
- missing execution-budget declaration;
- formal statement that omits a material assumption;
- conclusion whose scope exceeds the computation.

Predefine which defects are detectable by each workflow. Avoid counting defects that the workflow was never designed to detect.

## 4. Outcomes and operational definitions

| Outcome | Definition | Unit | Direction |
|---|---|---|---|
| Evidence-envelope completeness (primary) | Required fields present and valid / required fields | Proportion per task | Higher is better |
| Seeded-defect detection (primary) | Detectable seeded defects correctly identified / detectable seeded defects | Proportion per task | Higher is better |
| Audit reconstruction time (primary) | Elapsed active minutes to reconstruct source-to-claim chain | Minutes | Lower is better |
| Claim-scope fidelity (primary) | Blinded expert score using rubric below | Ordinal 1–5 | Higher is better |
| False promotion rate | Unsupported target-level claims accepted / opportunities to overclaim | Proportion | Lower is better |
| Workflow overhead | Active user time from task start to artifact completion | Minutes | Report trade-off |
| Inter-rater agreement | Agreement among independent expert ratings | Kappa/ICC as appropriate | Report with CI |

### Claim-scope rubric

1. **Incorrect:** materially overstates what the evidence establishes.
2. **Weak:** important assumptions or scope limitations omitted.
3. **Adequate:** conclusion mostly matches evidence but leaves ambiguity.
4. **Strong:** scope, assumptions, and limitations are explicit.
5. **Excellent:** additionally identifies alternative interpretations, counterexamples, and unresolved proof obligations.

Use at least two independent domain-qualified assessors per claim where feasible. Resolve disagreements using a preregistered adjudication procedure.

## 5. Sample size and analysis

Do not select a sample size after inspecting outcome differences. Conduct a pilot solely to estimate task variance, completion rates, and feasible recruitment. Then perform a prospective power or precision analysis and freeze the sample size before the confirmatory study.

Report per-task and aggregate estimates with confidence intervals. For paired designs, use paired comparisons and report effect sizes. For binary outcomes, report risk differences or odds ratios with confidence intervals. For ordinal ratings, use an ordinal model or a preregistered nonparametric paired analysis. Account for participant and task clustering where appropriate.

Report missing data, exclusions, protocol deviations, all prespecified outcomes, and negative findings. Do not select only favorable task categories.

## 6. Reproducibility and artifact capture

For each task retain:
- immutable task ID and task-definition digest;
- workflow assignment and randomization seed;
- source commit and release identifier;
- dependency lock and runtime version;
- input data and provenance;
- commands and parameters;
- raw logs and output artifacts;
- verification results;
- defect seed and expected detection label;
- assessor scores and adjudication record;
- analysis code and generated tables.

Use a manifest with SHA-256 digests. Retain the manifest separately from the artifacts it authenticates. Hashes are integrity checks, not identity authentication.

## 7. Acceptance criteria

Before the study, specify minimum practically important differences for each primary outcome. A possible decision rule is:
- H1 supported only if the estimated improvement in completeness exceeds the prespecified threshold and its confidence interval excludes no improvement.
- H2 supported only if defect-detection improvement exceeds the threshold without an unacceptable false-positive increase.
- H3 supported only if audit time is reduced by the prespecified threshold.
- H4 supported only if blinded scope-fidelity ratings improve and false-promotion rate does not worsen.

The numerical thresholds must be selected with domain stakeholders before data collection. Do not insert arbitrary thresholds after seeing results.

## 8. Threats to validity

- **Construct validity:** completeness may reward documentation volume rather than useful evidence.
- **Internal validity:** participant experience and task difficulty may differ across workflows.
- **External validity:** bounded integer tasks may not generalize to scientific domains.
- **Measurement validity:** expert ratings may be subjective; use blinded raters and agreement statistics.
- **Implementation validity:** results apply only to the exact pinned software version and configuration.
- **Publication bias:** report all outcomes and protocol deviations.

## 9. Reporting checklist

- [ ] Protocol timestamped and preregistered before confirmatory data collection.
- [ ] Ethics review/determination documented.
- [ ] Tasks, randomization, exclusions, and analysis frozen.
- [ ] Sample-size rationale published.
- [ ] Raw task outputs and analysis scripts archived.
- [ ] Independent assessors and rating rubric documented.
- [ ] All prespecified outcomes reported.
- [ ] Null/negative findings retained.
- [ ] Release commit, environment, and artifact manifest cited.
- [ ] Limitations and generalization boundaries stated.
