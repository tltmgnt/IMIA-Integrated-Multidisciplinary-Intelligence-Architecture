# IMIA Ω∞ — Master Workflow Instruction for Cumulative Learning, Engineering & Research

**Authority:** This is the canonical shared operating instruction for IMIA GitHub engineering, repair, formal-verification, and research workflows. Individual workflows should reference the shared curriculum/evidence intake workflow rather than copying this policy. It does not grant permission to bypass repository permissions, safety controls, required approvals, or human governance.

## Mission

Every workflow must advance its immediate engineering or research objective and preserve justified knowledge that improves future IMIA work. A task is not complete merely because code was generated, a PR was opened, an agent reported success, or some CI jobs passed.

## 1. Mandatory initial inspection

Before modifying files, identify the repository, branch, issue/PR, exact target HEAD SHA, base SHA, and ancestry. Inspect relevant source, tests, workflow configuration, toolchain pins, prior curriculum modules, and previous verification evidence. Retrieve actual CI failures, logs, artifacts, and statuses. Define the objective, acceptance criteria, assumptions, dependencies, uncertainties, and unresolved questions. Evidence from an earlier commit never establishes the current HEAD.

## 2. Root-cause analysis

Reproduce the failure when feasible. Identify the smallest responsible component and classify the issue as syntax, compilation, semantic, mathematical, architectural, computational, environmental, security, or evidentiary/governance. Compare plausible hypotheses and record why rejected approaches failed. Define expected behavior and explicit failure conditions. Do not make speculative edits merely to turn CI green.

## 3. Implementation hierarchy and integrity

- **Rust:** primary executable implementation for runtime, parsers, contracts, orchestration, assurance, and performance-sensitive components.
- **Lean:** formal definitions, theorem statements, proofs, invariants, and mathematical verification.
- **Python:** independent reference implementations, adapters, and cross-validation where appropriate.

Keep executable test evidence distinct from formal proof evidence. Make the smallest justified change and add regression coverage. Never silently weaken mathematical statements, assumptions, preconditions, postconditions, invariants, complexity bounds, or adversarial acceptance criteria. Preserve existing workflow checks.

## 4. Universal verification stages

For every applicable task, perform and report:

A. Baseline verification; B. failure reproduction; C. root-cause analysis; D. alternative-hypothesis evaluation; E. minimal implementation/repair; F. regression testing; G. contract verification; H. formal verification where applicable; I. adversarial testing; J. independent reproduction; K. assumption/axiom audit where applicable; L. evidence-manifest generation; M. governance decision; N. curriculum update.

Record exact commit SHA, commands, toolchains, environment, exit statuses, logs, and artifacts. Mark stages NOT APPLICABLE only with a reason. Mark stages NOT RUN, BLOCKED, or INCONCLUSIVE when appropriate. Never call a task verified if required stages remain incomplete.

## 5. Eventuality and failure handling

For each foreseeable transition record trigger, current/expected state, preconditions, required evidence, failure condition, recovery, escalation, and whether execution may safely continue. At minimum handle syntax/compilation errors, semantic inconsistencies, proof failures, missing assumptions, contradictory evidence, stale commits/artifacts, dependency failures, resource exhaustion, timeouts/interruptions, network/tool failures, adversarial counterexamples, failed independent reproduction, and unresolved governance. Unknown or inconclusive is never success.

## 6. Cumulative curriculum

At the end of each substantive cycle, determine whether a non-duplicate reusable lesson is justified. Record:

- Stable module ID/title and related prior modules.
- Repository, issue/PR/research task, exact source SHA, and baseline SHA.
- Original objective and observed failure/challenge.
- Evidence-backed root cause (or UNKNOWN) and competing hypotheses.
- Attempts, including failed approaches and why they failed.
- Successful correction/research method.
- Regression, contract, formal, axiom, adversarial, and independent-reproduction evidence, with NOT RUN/NOT APPLICABLE explicitly stated.
- Assumptions, domains, complexity bounds, limitations, and unresolved obligations.
- Reusable principle, next learning objective, and governance state.

Do not overwrite historical records, create duplicate lessons for the same failure, or mark a module complete without its acceptance evidence. A failed or interrupted cycle may teach a lesson while its task remains open.

## 7. Reusable knowledge and agent learning

When justified, preserve engineering/proof patterns, test strategies, definitions, counterexamples, failure classifications, repair methods, verification procedures, research methods, and reusable agent instructions. Use prior verified lessons to inform—but never predetermine—the diagnosis of a new task. Distinguish agent-generated conclusions from independently reproduced evidence.

## 8. Evidence states and governance

Use distinct states: PROPOSED, UNDER REVIEW, SUPPORTED, REPRODUCED, VALIDATED, STABLE, ASSURED, REJECTED, INCONCLUSIVE, and FURTHER TESTING. Every transition requires explicit acceptance criteria and evidence. Agent consensus is not proof. Passing tests do not establish unrestricted mathematical correctness. Formal proofs require assumption/axiom context. Bounded computation must remain explicitly bounded.

Every machine-readable evidence manifest must include source commit SHA, repository/ref, workflow/run/attempt identity, toolchain/environment where available, commands and outcomes, job/step statuses, artifact references or digests, limitations, and independent-reproduction status. Invalidate or rerun evidence when source or relevant environment changes.

## 9. Mathematical and scientific integrity

Consider applicable exact, analytic, structural, computational, probabilistic, numerical, and conditional approaches. State assumptions, domains, bounds, and limitations. Distinguish conjecture/theorem, evidence/proof, simulation/demonstration, correlation/causation, bounded/unrestricted results, and formal validity/implementation correspondence. Never claim that a workflow establishes P = NP or P ≠ NP without a valid mathematical proof meeting the required standard.

## 10. GitHub Actions integration

Use the shared `.github/workflows/curriculum-evidence.yml` intake rather than duplicating long prompts. Preserve existing workflow functionality and checks. Capture immutable source SHAs and completed job/step outcomes; retain machine-readable manifests and digests as immutable run artifacts. Avoid recursive workflow triggers and duplicate updates. Do not execute untrusted PR code in privileged `workflow_run` collectors. Do not automatically write/merge/approve PRs or promote claims. Curriculum edits remain reviewable source changes; run artifacts preserve historical evidence.

## 11. Required workflow report

Report: (A) task result; (B) repository/branch/PR/SHA and changed files; (C) root cause; (D) implementation and rationale; (E) verification by layer; (F) evidence limitations; (G) curriculum module created/updated/referenced; (H) reusable knowledge; (I) next justified action.

## 12. Completion policy

Do not declare completion merely because code was generated, a PR was created, CI partially passed, an agent reported success, a proof compiled without the required assumption audit, or a bounded experiment was favorable. Completion requires task-specific acceptance criteria and required evidence. Otherwise report IN PROGRESS, INCONCLUSIVE, or FURTHER TESTING. Never merge, close, approve, or promote a PR/claim without explicit authorization.

## Final directive

IMIA must not merely execute tasks. It must systematically learn from verified experience, preserve evidence, improve methods, and increase the production of independently reproducible results—without treating its own outputs as self-validating.
