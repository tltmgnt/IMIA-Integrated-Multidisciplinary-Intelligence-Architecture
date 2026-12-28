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


## W27.73 — P vs NP Gate B3b.5: unary scan per-step stack accounting

- **Work item:** [PR #971](https://github.com/tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture/pull/971), `formal/lean/IMIA/Complexity/SATBinTM2UnaryScan.lean`.
- **Objective:** Prove that one successful unary scan transition decreases the input-stack length by exactly one and increases the frame-counter length by exactly one, deriving both from the existing `satBinUnaryScan_true_step` transition theorem.
- **Baseline:** `50e4b35b9861234dba6e7ceaf71a9d1a29abccdf` (main; confirmed merge-base ancestor).
- **Initial failing PR head:** `e3459c76eb315dcb7321977fee261c142b3e75eb`.
- **Repair commit:** `5f9f0103084f653ca1c85c52c79a646afb461a5c` (subsequent workflow/docs changes are also present on the PR branch; always use the latest PR head for acceptance).
- **Observed failure:** Exact-head CI's retained pre-adversarial sandbox artifact recorded Lean 4.37.1 and a failed build of `IMIA.Complexity.SATBinTM2UnaryScan`. Diagnostics at source lines 98 and 107 were `unexpected token '='; expected ':=', 'where' or '|'`. The sandbox artifact was associated with the PR merge checkout SHA `e132e463688970a860997fc0528c28a016c2498f`; the corresponding PR source head was `e3459c76...`.
- **Root cause:** The theorem types used the pipeline form `|>.length` directly after the structure field application `.stk stackKey`. Lean's parser rejected the expression before proof tactic elaboration. This is a syntax/term-boundary failure, not evidence of a false stack-accounting proposition.
- **Competing hypotheses:** (1) a semantic mismatch in `satBinUnaryScan_true_step`; (2) a tactic or simplifier failure; (3) parser ambiguity in the projected stack-length expression. The compiler diagnostics locate the failure at the equality token in the theorem type, before either tactic is run, supporting (3).
- **Attempts and rejected approaches:** No changes were made to machine semantics, theorem propositions, hypotheses, assumptions, or tactic strategy. A tactic rewrite would not address a parser error and was therefore rejected.
- **Corrective method:** Parenthesize the projected stack list and apply `.length` to the completed expression: `((stepAux ...).stk key).length`. Retain the existing `rw [satBinUnaryScan_true_step ...]` and `simp [Function.update ...]` proof structure.
- **Regression/formal evidence:** The two accounting theorems remain explicit Lean proof obligations. On initial head `e3459c76...`, the Lean build failed at parsing and the aggregate CI failed; the pre-adversarial sandbox artifact was retained. The correction is committed as `5f9f0103...`; exact-head post-repair Lean build is **PENDING** at the time this lesson was written.
- **Other CI evidence at initial head:** Python test/lint, Rust assurance, annotation governance, GUDHI, SymPy, M51 equivalence, ResearchOS assurance, Lean identity obligation, and real Lean replay jobs passed. The main CI, three-language formal job, and canonical polynomial workflow failed because the formal build did not complete. The D5 axiom audit did not run after the earlier sandbox failure.
- **Adversarial testing:** NOT RUN for these two lemmas; the PR scope is per-transition accounting, not the full parser or complete repeated scan.
- **Independent reproduction:** NOT PERFORMED.
- **Assumptions and limitations:** These lemmas concern one successful transition under `hinput : stackState input = true :: rest`. They do not prove the repeated-scan invariant, delimiter reachability after exactly n iterations, suffix preservation across the full run, complete pair framing, a polynomial-time witness, or P ≠ NP.
- **Reusable lesson:** In Lean, make the boundary between structure projection/application and subsequent list operations explicit when parser diagnostics point at a later equality token. Diagnose parse/elaboration phase before changing tactics or theorem semantics. Retain the exact CI artifact and distinguish PR head SHA from the synthetic pull-request merge checkout SHA.
- **Outstanding work:** Confirm the corrected exact PR-head build; run aggregate `lake build IMIA.PvsNPAssurance IMIA`; run D5 declaration-level axiom audit; inspect retained artifacts; then perform the applicable adversarial and independent reproduction review. Do not mark this lesson or PR fully assured until those criteria pass.
- **Governance state:** FURTHER TESTING / UNDER REVIEW.
