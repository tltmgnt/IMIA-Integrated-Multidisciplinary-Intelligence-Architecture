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
