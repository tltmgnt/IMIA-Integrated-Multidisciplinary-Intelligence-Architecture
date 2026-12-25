# IMIA Ω Institutional Pilot and Adoption Guide

**Audience:** university leadership, research offices, principal investigators, IT/security teams, libraries, research-computing centers, and public-sector research organizations.

> This is not a security certification, legal opinion, procurement determination, or compliance attestation. Institutional authorities must review the actual deployment, data, contracts, and intended use.

## 1. Adoption principles

- Start with a narrow, low-consequence research workflow.
- Use public, synthetic, or specifically approved data.
- Compare against an existing baseline.
- Define acceptance criteria before the pilot.
- Separate software correctness from scientific validity.
- Preserve human accountability.
- Require security, privacy, accessibility, and records review before broader deployment.
- Stop when essential evidence or authorization is missing.

## 2. Staged adoption model

### Stage 0 — Discovery
Identify user groups, workflow pain points, intended and prohibited uses, existing tools, data classifications, and accountable owners.

**Exit evidence:** approved pilot charter and named sponsor.

### Stage 1 — Technical evaluation
Pin repository commit and environment; install and run documented examples; inspect code, tests, and dependencies; evaluate errors and resource limits; document unsupported features.

**Exit evidence:** technical report with exact commands and results.

### Stage 2 — Controlled pilot
Select representative non-sensitive tasks; define metrics and protocol in advance; train participants; retain artifacts; independently review a sample; record failures and workarounds.

**Exit evidence:** pilot report with sample size, uncertainty, negative results, and limitations.

### Stage 3 — Deployment readiness review
Review threat model, authentication, authorization, data flow, privacy, retention, backup, restore, monitoring, incident response, dependency management, accessibility, ownership, licensing, and procurement.

**Exit evidence:** approvals from relevant institutional authorities and remediation plan.

### Stage 4 — Limited operational use
Deploy only approved use cases with scoped permissions, operating procedures, human review, monitoring, incident escalation, version control, change management, and periodic reassessment.

**Exit evidence:** operational acceptance and scheduled review.

## 3. Pilot charter

| Field | Required content |
|---|---|
| Sponsor | Accountable institutional role |
| PI / owner | Named research lead |
| Use case | One bounded workflow |
| Intended users | Roles and approximate number |
| Prohibited use | Explicit exclusions |
| Data | Classification, owner, license, sensitivity |
| Baseline | Existing process and performance |
| Duration | Start, end, review dates |
| Metrics | Primary and secondary measures |
| Human oversight | Reviewer roles and escalation |
| Security | Environment, access, logs, retention |
| Exit criteria | Continue, revise, or stop thresholds |

## 4. Evaluation measures

Choose and define measures before the pilot:
- task correctness against trusted references or adjudicated outcomes;
- evidence completeness;
- traceability of inputs, versions, methods, and decisions;
- counterexample detection;
- reproducibility under a declared rerun procedure;
- qualified-review effort;
- user effort and training burden;
- failure rate and recovery behavior;
- compute, storage, licensing, integration, and support cost;
- learning outcomes, where relevant.

Report denominators, sample sizes, missing observations, uncertainty, and adverse outcomes. Avoid a composite score unless its weighting and validity are justified.

## 5. Security and privacy checklist

- [ ] Data classification and permitted use approved.
- [ ] Data flows and external dependencies mapped.
- [ ] Authentication and least-privilege authorization defined.
- [ ] Secrets and signing-key custody and rotation documented.
- [ ] Logs do not expose sensitive data or credentials.
- [ ] Retention and deletion behavior verified.
- [ ] Backup and restore tested.
- [ ] Vulnerability and dependency management assigned.
- [ ] Threat model includes malicious inputs and compromised dependencies.
- [ ] Incident response and escalation documented.
- [ ] Third-party services and subprocessors reviewed.
- [ ] Accessibility and user support addressed.

Hash-linked logs and signed attestations are not substitutes for secure operations, independent key custody, or a trusted deployment boundary.

## 6. Research integrity and governance

Define who may create, review, accept, reject, and publish claims; evidence required for each state transition; conflict-of-interest disclosure; retention of negative and inconclusive results; corrections and retractions; AI-assistance disclosure; ownership of data, code, and outputs; and independent review.

Do not permit an agent or confidence score to silently promote a hypothesis into accepted knowledge.

## 7. Roles and responsibilities

| Role | Responsibility |
|---|---|
| Executive sponsor | Scope, resources, risk acceptance |
| PI / research owner | Scientific design and interpretation |
| Domain expert | Domain assumptions and validation |
| Research software engineer | Reproducible implementation and maintenance |
| IT / security | Deployment controls and incident response |
| Privacy / legal office | Data, contract, and regulatory review |
| Data steward / librarian | Provenance, metadata, retention |
| Independent evaluator | Baseline comparison and review |
| End users | Responsible use and issue reporting |

Conflicts and approval authority must remain explicit even when one person holds multiple roles.

## 8. Procurement questions

Clarify software and dependency licenses; data ownership and permitted processing; availability and support commitments; security incident notification; subprocessors and data residency; IP and publication rights; export controls; audit rights; termination, export, and deletion; maintenance and end-of-life policy.

A public repository or successful demo does not answer these questions.

## 9. Go / revise / stop

**GO:** the scoped use case meets predeclared technical and research criteria, risk owners approve residual risks, and required institutional reviews are complete.

**REVISE:** value is plausible but measurable deficiencies remain and a bounded remediation plan exists.

**STOP:** data use is unauthorized, safety or security risks are unacceptable, essential correctness requirements cannot be met, or no accountable owner exists.

## 10. Sample decision memo

**Decision:** [GO / REVISE / STOP]

**Approved use case:** [specific bounded workflow]

**Environment and version:** [deployment, commit, configuration]

**Evidence reviewed:** [pilot report, test results, security and privacy reviews]

**Known limitations:** [list]

**Residual risks and owner:** [risk, owner, mitigation]

**Prohibited uses:** [list]

**Conditions:** [training, access, monitoring, review]

**Reassessment date:** [date]

**Approving roles:** [roles and approvals]

**Adoption principle:** institutional trust must be earned through scoped evidence, independent review, and operational controls—not inferred from architectural ambition.
