# IMIA Ω∞ Cumulative Engineering & Research Curriculum

## Purpose and governing policy

This is the repository's canonical cumulative curriculum. It complements `docs/MATHEMATICS_RESEARCH_CURRICULUM.md` and is governed by `docs/WORKFLOW_CURRICULUM_PROMPT.md`. Do not create a parallel curriculum tree for the same lessons.

Every substantive engineering/research cycle should advance its immediate objective and preserve justified, non-duplicate learning. Failed or interrupted work can contribute a lesson, but remains incomplete until its acceptance criteria are met.

## Required module record

| Field | Required content |
|---|---|
| Module ID/title | Stable identifier and learning objective |
| Work item | Repository, issue, PR, campaign, or experiment |
| Exact source/baseline | Full commit SHA(s), branch/ref, and ancestry |
| Objective | Intended behavior or research question |
| Failure/challenge | Actual diagnostics, counterexample, or unanswered question |
| Root cause | Evidence-backed explanation or UNKNOWN |
| Competing hypotheses | Alternatives and selection rationale |
| Attempts | Successful and failed approaches, with reasons |
| Correction/method | Smallest justified repair or research method |
| Verification | Commands, versions, exit statuses, logs, artifacts |
| Formal assumptions | Theorem statement, dependencies, axioms, domain |
| Adversarial review | Counterexamples, boundary coverage, NOT RUN if absent |
| Independent reproduction | Independent actor/environment/result or NOT PERFORMED |
| Limitations | Scope, bounds, unverified claims, unresolved obligations |
| Reusable lesson | Transferable method and linked prior modules |
| Follow-on work | Next justified task |
| Governance state | Explicit state and acceptance evidence |

Use the knowledge states PROPOSED, UNDER REVIEW, SUPPORTED, REPRODUCED, VALIDATED, STABLE, ASSURED, REJECTED, INCONCLUSIVE, and FURTHER TESTING. Never promote a state by agent consensus alone.

## Proposed learning progression

- E1 — Repository identity, baseline ancestry, and stale-evidence invalidation.
- E2 — Failure reproduction and evidence-backed root-cause analysis.
- E3 — Minimal repair, regression protection, and scope discipline.
- E4 — Rust executable contracts and runtime assurance.
- E5 — Lean theorem statements, proof dependencies, assumptions, and axioms.
- E6 — Adversarial tests, malformed inputs, boundary cases, and counterexamples.
- E7 — Independent reproduction and reference implementations.
- E8 — Immutable evidence manifests and governance.
- E9 — Exact, analytic, structural, computational, probabilistic, numerical, and conditional research routes.
- E10 — Integrated discovery-to-assurance research cycles.

These are learning objectives, not claims that the modules are complete.

## Failure-to-learning cycle

Inspect → reproduce → diagnose → compare hypotheses → repair/research → regression test → contract check → formal check → adversarial challenge → independent reproduction → manifest → governance → curriculum update.

## Evidence interpretation

- A CI pass means only that declared checks passed on that exact revision.
- A Lean build means only that configured Lean targets elaborated under the recorded toolchain.
- A theorem proves only its encoded proposition under its assumptions and trusted computing base.
- A digest supports integrity comparison, not authenticity or truth.
- A bounded computation supports only its declared finite domain and resource budget.
- Agent consensus is not independent verification.

## Workflow integration

- Master policy: `docs/WORKFLOW_CURRICULUM_PROMPT.md`.
- Evidence intake: `.github/workflows/curriculum-evidence.yml`.
- Intake output: immutable per-run artifact with manifest, digest, job/step outcomes when triggered by `workflow_run`, and a curriculum contribution template.
- Historical evidence is retained as artifacts; lesson changes are committed as reviewed source updates. The intake workflow does not itself certify claims, complete modules, or write to repository branches.

## Current module index

See the task-specific modules linked from the curriculum's module index. Each module must record its exact source and baseline SHAs and remain UNDER REVIEW until its own acceptance criteria are evidenced.
