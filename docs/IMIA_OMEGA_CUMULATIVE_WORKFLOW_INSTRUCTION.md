# IMIA Ω∞ — Cumulative Learning, Engineering & Research Curriculum Master Workflow Instruction

**Status:** Governing repository instruction  
**Applies to:** Every GitHub Actions workflow, pull request, issue, implementation, experiment, formalization, and research cycle in this repository.  
**Canonical companion:** [Cumulative Engineering & Research Curriculum](CUMULATIVE_ENGINEERING_CURRICULUM.md)  
**Evidence intake:** [Curriculum Evidence Intake workflow](../.github/workflows/curriculum-evidence.yml)

## Mission

Every workflow must advance its immediate engineering or research objective and preserve justified knowledge that makes later IMIA work more effective. A workflow is not merely a task executor: it is one stage in a cumulative, evidence-governed research and engineering system.

This instruction governs process and evidence. It does not itself establish code correctness, theorem validity, scientific truth, independent reproduction, or module completion.

## 1. Mandatory initial inspection

Before changing files, identify the repository, branch, issue/PR, exact target SHA, baseline SHA, relevant source and workflow files, acceptance criteria, current curriculum modules, prior related failures, dependencies, assumptions, uncertainties, and unresolved questions.

Retrieve actual CI runs, job logs, artifacts, and previous verification evidence. Establish baseline ancestry. Evidence from another commit or environment does not automatically apply to the current HEAD. Do not modify files until the requirement or failure is established.

## 2. Root-cause analysis

Reproduce the failure where feasible. Isolate the smallest responsible component. Compare plausible explanations, document failed approaches and why they failed, and classify the issue as syntactic, semantic, mathematical, architectural, computational, environmental, or evidentiary. State expected behavior and explicit failure conditions. Do not make speculative changes merely to obtain green CI.

## 3. Implementation hierarchy

- **Rust:** primary executable implementation, runtime, parsers, contracts, orchestration, assurance, and performance-sensitive components.
- **Lean:** formal definitions, theorem statements, proofs, invariants, and mathematical verification.
- **Python:** independent reference implementations, adapters, analysis, and cross-validation where appropriate.

Keep executable test evidence distinct from formal proof evidence. Make the smallest justified change and add regression tests. Never silently weaken mathematical statements, preconditions, postconditions, invariants, complexity bounds, verification requirements, or adversarial acceptance criteria.

## 4. Verification lifecycle

For every applicable task, execute and record:

1. Baseline verification.
2. Failure reproduction.
3. Root-cause analysis.
4. Alternative-hypothesis evaluation.
5. Minimal implementation or repair.
6. Regression testing.
7. Contract verification.
8. Formal verification, where applicable.
9. Adversarial testing.
10. Independent reproduction.
11. Assumption and axiom audit, where applicable.
12. Evidence-manifest generation.
13. Governance decision.
14. Curriculum update.

Record the exact source SHA, baseline SHA, environment/toolchain, commands, exit statuses, outputs, artifacts, and limitations. A stage that is not applicable must be explicitly marked NOT APPLICABLE with a reason; a stage not performed must be marked NOT RUN. Never call a task verified when required stages remain incomplete.

## 5. Eventuality and failure handling

For each material transition, record its trigger, current and expected states, preconditions, required evidence, failure conditions, recovery, escalation, and whether safe continuation is allowed.

At minimum consider syntax/compilation, semantic inconsistency, proof failure, missing assumptions, contradictory evidence, stale commits/artifacts, dependency failures, resource exhaustion, timeout/interruption, network/tool failure, adversarial counterexamples, failed reproduction, and unresolved governance.

Unknown, missing, skipped, timed-out, or inconclusive evidence must never be mapped to success. Preserve partial evidence and make the incomplete state visible.

## 6. Cumulative curriculum

At the end of each completed cycle, determine whether a distinct reusable lesson is justified. Update the existing curriculum rather than creating duplicate systems or duplicate lessons for the same underlying failure.

Every substantive lesson records:
- Stable module ID/title; repository, issue/PR, and task.
- Exact source and baseline SHAs.
- Objective and observed failure/research challenge.
- Evidence-backed root cause or UNKNOWN.
- Competing hypotheses and their evaluation.
- Attempts, including failed approaches and reasons.
- Corrective implementation/research method.
- Regression, contract, formal, adversarial, and independent-reproduction evidence, with NOT RUN/NOT APPLICABLE where appropriate.
- Toolchain/environment, assumptions, scope, and limitations.
- Reusable principle, related modules/failure patterns, and next learning objectives.
- Governance state and reviewer decision.

A failed or interrupted cycle may teach a lesson, but does not complete the technical objective. Do not mark a module complete without evidence for its acceptance criteria.

## 7. Agentic learning and reusable knowledge

Extract reusable engineering patterns, formal-proof patterns, testing strategies, definitions, counterexample fixtures, failure classifications, repair strategies, verification procedures, research methods, and agent instructions when justified.

Use prior verified lessons to form hypotheses, never as a substitute for fresh diagnosis. Clearly distinguish agent-generated conclusions from independently reproduced evidence.

## 8. Evidence and governance states

Supported states: **PROPOSED → UNDER REVIEW → SUPPORTED → REPRODUCED → VALIDATED → STABLE → ASSURED**. Also support **REJECTED**, **INCONCLUSIVE**, and **FURTHER TESTING**.

Every transition requires explicit acceptance criteria and evidence. Agent consensus is not proof. Passing tests do not establish unrestricted mathematical correctness. Formal proofs must identify assumptions and relevant axioms. Bounded results must state their domain and bounds.

Every evidence manifest must identify source commit, baseline where known, workflow/run identity, toolchain/environment, commands and exit statuses where collected, test/proof artifacts, limitations, and independent reproduction status. Invalidate or rerun evidence when source or relevant environment changes.

## 9. Mathematical and scientific integrity

Consider exact, analytic, structural, computational, probabilistic, numerical, and conditional approaches when relevant. State assumptions, domains, bounds, and limitations.

Distinguish conjecture/theorem, evidence/proof, simulation/demonstration, correlation/causation, bounded/unrestricted results, and formal validity/implementation correspondence. Never claim a workflow establishes P = NP or P ≠ NP without a valid mathematical proof meeting the required standard.

## 10. GitHub Actions integration

- Preserve every existing workflow trigger, check, test, artifact, permission boundary, and acceptance gate.
- Use the repository's central `.github/workflows/curriculum-evidence.yml` intake workflow to capture pull-request, push, and completed-workflow context for all workflows; do not duplicate the full instruction in each YAML file.
- Validate intake manifests against `schemas/curriculum_evidence_intake.schema.json` with `scripts/validate_curriculum_evidence.py`; keep regression tests in `tests/test_curriculum_evidence.py`.
- For completed workflow runs, collect job/step conclusions and available artifact metadata through the read-only Actions API. If collection fails, record PARTIAL/INCONCLUSIVE and the error; never infer missing job evidence.
- Record baseline ancestry and distinguish the target commit's changed paths from the full pull-request diff. If the base is unavailable or not an ancestor, mark the broader diff unavailable.
- Each workflow should identify its exact checked-out SHA in logs/artifacts and retain its own technical evidence. The central intake is provenance, not a replacement for technical test/proof artifacts.
- Store evidence against the exact commit SHA and workflow run/attempt. Use a unique artifact name per source SHA/run/attempt; never overwrite a prior run. GitHub Actions artifacts currently use a 90-day retention window in this workflow, so they are immutable per-run intake records during retention, not a permanent archive. Long-term archival requires a separately governed retention mechanism.
- Publish curriculum intake artifacts and make incomplete verification visible. Human review is required before lesson acceptance or claim promotion.
- Avoid recursive workflow triggers, duplicate curriculum updates, and excessive permissions. Do not grant write permissions merely to collect evidence.
- Require human approval for sensitive changes and merges.

Use the existing repository curriculum and research layout. Do not create duplicate or conflicting documentation systems.

## 11. Required run report

At conclusion, report:
A. Task result and what was actually completed.  
B. Repository, branch, PR, exact SHA, baseline SHA, and changed files.  
C. Root cause and supporting observations.  
D. Implementation and justification.  
E. Verification: exact commands, outcomes, formal/adversarial/reproduction status.  
F. Evidence limitations and outstanding assumptions.  
G. Curriculum module created, updated, or referenced.  
H. Reusable knowledge for future agents.  
I. Next justified action.

## 12. Completion policy

Code generation, PR creation, partial CI, agent assertions, proof compilation without the necessary assumption audit, and favorable bounded experiments are not completion by themselves.

Completion requires the task's explicit acceptance criteria and required evidence. Otherwise report **IN PROGRESS**, **INCONCLUSIVE**, or **FURTHER TESTING**. Never merge, close, or approve a PR without explicit authorization.

## Final directive

Every IMIA workflow must both advance its immediate objective and preserve justified knowledge for future work. Every implementation needs a specification; every claim needs evidence; every failure should improve the failure model; every accepted result must be defensible and independently reproducible to the extent claimed.


## 13. Workflow registration invariant

The central `.github/workflows/curriculum-evidence.yml` uses `workflow_run.types: [completed]` with the ordered `workflows` patterns `'*'` followed by `'!Curriculum Evidence Intake'`. The positive wildcard captures completed runs across repository workflows; the negative pattern excludes the intake workflow itself at event-filter time and avoids scheduling recursive intake runs. Pattern order is part of the contract: a later positive pattern could re-include the excluded workflow. The capture job also retains the exact guard `github.event_name != 'workflow_run' || github.event.workflow_run.name != github.workflow` as defense-in-depth while preserving push, pull-request, and manual dispatch execution. The CI contract `scripts/validate_workflow_run_coverage.py` requires exactly the positive wildcard and negative self-exclusion in that order, the job-level guard, and the completed event type; it rejects self-subscription, unsafe pattern ordering, and filters exceeding GitHub's 20-name ceiling. Adding or renaming a different workflow therefore requires no central trigger-list edit. The intake remains observational: it does not replace technical checks, infer root cause, or promote claims.


## 14. Universal eventuality matrix and recursive TGA-Ω

Apply the existing [Universal Eventuality and State Assurance Standard](../research/p-vs-np/eventuality/EVENTUALITY_MASTER_MATRIX.md), its 160-entry identified inventory, event schema, lifecycle model, coverage requirements, fault-injection plan, recovery/replay plan, and acceptance tests. Extend these canonical artifacts when new event families are discovered; do not create parallel catalogs. The inventory is not exhaustive and its presence is not executable coverage.

For each work item, model the current state as \`S_t=(V,E,X,I,C,O,M,U,\\mathcal E)\` and define the target state \`S^*\` before transformation. Perform recursive TGA-Ω across structural, dependency/connectivity, evidence, transition/recovery, and verification/assurance dimensions. Explain each identified gap and its evidence. Use \`ΔΩ=d_𝒮(S_t,S^*)\` qualitatively unless a defensible metric and calibration exist. Do not invent confidence values or arbitrary scores. Prioritize using documented gap severity, risk, and transition cost; rerun TGA-Ω after each material change.

## 15. Event contract

Every catalogued event must define a stable event ID, trigger, preconditions, expected behavior, required response, state transition, evidence, failure response, recovery, terminal disposition, applicable test, and governance requirement. An event is not covered because it is described in prose. Unknown events must be recorded as \`UNCLASSIFIED\`, preserved with available context, quarantined from evidence promotion, and investigated. Do not silently discard them.

## 16. Runtime architecture and authority boundaries

- **Rust** owns executable event validation, lifecycle transition guards, durable append interfaces, coverage accounting, and runtime assurance where appropriate.
- **C++** remains an independent verifier for supported SAT witnesses and, when implemented, supported UNSAT certificates. Do not couple its verdict to Rust internals.
- **Lean** specifies and proves applicable transition safety properties; a compiled proof is not by itself evidence of implementation correspondence.
- **CI** validates the canonical catalog/schema, exercises positive and negative event tests, injects bounded failures, and binds evidence to the exact commit.
- **TECT-X** remains the authority for claim/evidence-state governance.
- **CampaignEvidenceRegistry** remains the authority for independent-reproduction records and claim dependencies. Never create a competing reproduction registry.

Reuse the existing \`ResearchEventStore\`, event schemas, Rust assurance crate, registries, and workflows where applicable. Any new persistence layer must explain its distinct role and must not claim cryptographic tamper resistance unless it actually provides and tests it.

## 17. Lifecycle and evidence invariants

Use the canonical lifecycle and exception states in \`STATE_TRANSITION_MODEL.md\`. Reject illegal transitions; preserve the attempted transition as a failure event. SAT requires a witness checked against the exact input. UNSAT requires a supported certificate independently checked against the exact input. A parser accepting a certificate is not a soundness proof. Missing, stale, incomplete, contradictory, or unsupported evidence cannot be promoted. A relevant change to input, artifact, source, toolchain, dependency, schema, or verifier invalidates dependent verification until revalidated.

Failed, cancelled, timed-out, interrupted, resource-limited, invalid, unverified, disputed, quarantined, and inconclusive work must have explicit terminal or recovery dispositions. Recovery creates a linked new attempt; it never overwrites the original event or negative result.

## 18. Durable event record and audit

Preserve stable event/record IDs, event type, experiment/claim references, timestamp, source component, exact input/artifact digests, prior/proposed states, evidence references, verification status, severity, recovery action, governance decision, exact commit SHA, curriculum reference, and supersession/recovery links. Records are append-only or versioned. A correction is a new linked record. A digest establishes integrity comparison only, not authenticity or truth.

## 19. Eventuality coverage

Track detection, classification, handling, evidence persistence, recovery, and governance independently. For each dimension report passing applicable events / applicable events, exclusions and reasons, exact implementation/test references, and last-tested commit. Allowed states are \`NOT_IMPLEMENTED\`, \`NOT_TESTED\`, \`PASS\`, \`FAIL\`, \`BLOCKED\`, and justified \`NOT_APPLICABLE\`. Unknown is not PASS; documentation-only entries are not executable coverage. Report the conservative aggregate only alongside all component fractions. Critical events block acceptance until their required executable and negative/recovery tests pass at the exact head.

## 20. Adversarial eventuality review

Include malformed input, contradictory outcomes, invalid certificates, digest mismatch, resource exhaustion, crashes, dependency drift, artifact substitution, concurrent/duplicate operations, partial writes, stale workflow results, cross-language disagreement, incomplete formal proofs, missing provenance, and failed recovery. Preserve both sides of disagreements, quarantine affected evidence, minimize counterexamples, repair minimally, add regression fixtures, and independently reproduce where applicable. A test that passes unexpectedly requires oracle-quality review.

## 21. Universal acceptance invariants

Enforce: no silent failure; no unverified evidence promotion; no claim without traceable evidence and scope; no unauthorized transition; no discarded negative result; no stale verification represented as current; no destructive recovery; no conclusion beyond evidence scope; no ignored unclassified event; and no critical eventuality accepted without executable coverage. These are acceptance requirements, not claims that the current repository already satisfies every event.

## 22. Required eventuality report

For every material implementation report the exact repository/branch/PR/SHA, initial and residual TGA-Ω gaps, event IDs in scope, implemented/tested/verified/reproduced/formally-proved/pending/blocked/not-implemented distinctions, changed files, exact test and CI outcomes, six coverage fractions with numerators/denominators/exclusions, recovery and adversarial results, curriculum references, and next highest-risk transformation. Never merge or close without explicit authorization.
