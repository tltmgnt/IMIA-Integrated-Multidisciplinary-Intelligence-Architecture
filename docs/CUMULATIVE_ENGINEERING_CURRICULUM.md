# IMIA Ω∞ Cumulative Engineering & Research Curriculum

## Purpose

This curriculum converts verified engineering and research experience into reusable learning. It complements, and does not replace, the Mathematics Research Curriculum, Verification Policy, and existing research-cycle documentation.

The curriculum is cumulative: a new lesson links to prior lessons, records what changed in understanding, and preserves unresolved obligations. It is not a claim that the system learns autonomously or that a passing workflow proves scientific validity.

## Governing rules

1. Inspect the exact repository, branch, pull request, and commit before changing code.
2. Reproduce failures and diagnose root causes before proposing repairs.
3. Compare plausible hypotheses and record rejected approaches.
4. Keep Rust as the primary executable engineering language where applicable; use Lean for formal definitions and proofs; use Python for independent references and adapters.
5. Preserve existing specifications, tests, and workflow gates. Never weaken checks merely to obtain a green result.
6. Separate runtime tests, contracts, formal compilation, theorem review, adversarial testing, and independent reproduction.
7. Bind every evidence record to an exact source commit and relevant toolchain/environment.
8. Invalidate or rerun evidence when its source or relevant environment changes.
9. Distinguish bounded computation from unrestricted claims and proof-checker acceptance from statement fidelity.
10. Never merge, approve, close, or promote a claim without the required authorization and evidence.

## Curriculum module record

Every substantive completed cycle should create or update a module using this record:

| Field | Required content |
|---|---|
| Module ID and title | Stable identifier and concise learning objective |
| Work item | Repository, issue, PR, research campaign, or experiment |
| Exact source | Full commit SHA and relevant baseline SHA |
| Objective | What was intended |
| Failure or challenge | Observed behavior, diagnostics, or unanswered question |
| Root cause | Evidence-backed explanation; use UNKNOWN when unresolved |
| Hypotheses | Competing explanations and reasons for rejection/selection |
| Attempts | Changes tried, including unsuccessful approaches |
| Corrective method | Minimal justified repair or research method |
| Verification | Commands, versions, results, logs, and artifact references |
| Adversarial review | Counterexamples, boundary tests, and unresolved attack surface |
| Independent reproduction | Independent actor/environment and exact outcome, or NOT PERFORMED |
| Assumptions and limitations | Scope, axioms, bounds, dependencies, and known gaps |
| Reusable lesson | Technique that may transfer to future work |
| Follow-on work | Next justified task and prerequisites |
| Governance state | Proposed, under review, supported, reproduced, validated, stable, assured, rejected, inconclusive, or further testing |

Do not invent missing fields. Use explicit NOT RUN, NOT AVAILABLE, UNKNOWN, or INCONCLUSIVE values.

## Suggested module progression

- E1 — Repository and baseline integrity: branches, ancestry, immutable commit identity, and exact-head evidence.
- E2 — Failure reproduction and diagnosis: parser, compiler, test, contract, semantic, environmental, and evidence failures.
- E3 — Minimal repair engineering: hypothesis comparison, scope control, regression protection, and rollback reasoning.
- E4 — Rust implementation assurance: executable behavior, contracts, interfaces, and resource constraints.
- E5 — Lean formal assurance: definitions, theorem statements, proof dependencies, axioms, and trusted computing base.
- E6 — Adversarial verification: malformed inputs, boundary conditions, counterexamples, mutation and negative testing.
- E7 — Independent reproduction: clean-room builds, separate references, and reviewer independence.
- E8 — Evidence and governance: provenance, manifests, claim-state boundaries, and stale-evidence invalidation.
- E9 — Research-method selection: exact, analytic, structural, computational, probabilistic, numerical, and conditional routes.
- E10 — Integrated research cycle: discovery through representation, hypothesis, experiment, challenge, verification, reproduction, and review.

These are proposed learning modules, not completed achievements. Mark a module complete only when its own acceptance criteria and evidence are recorded.

## Failure-to-learning loop

Inspect → Reproduce → Diagnose → Compare hypotheses → Repair or revise → Test → Prove where applicable → Adversarially challenge → Independently reproduce → Record evidence → Review → Update curriculum.

A failed or interrupted cycle can still contribute a lesson, but its technical objective must remain open.

## Evidence interpretation

- A successful CI job establishes only that its declared checks passed for the checked-out revision.
- A Lean build establishes elaboration/build success for the configured target, not correctness of an informal interpretation.
- A proof establishes the encoded proposition under its assumptions and trusted computing base.
- A digest supports integrity comparison; it does not establish authenticity or truth.
- A bounded search result applies only to its declared finite domain and budget.
- Agent consensus is not independent verification.

## Current implementation boundary

The companion workflow `.github/workflows/curriculum-evidence.yml` is the shared intake for repository workflows. On completion of any other named workflow, it captures exact source commit metadata, parent workflow/run identity, job and step outcomes, runner metadata, a SHA-256 manifest digest, and a curriculum contribution template in an immutable per-run artifact. It excludes itself from its `workflow_run` trigger to avoid recursion. The intake records provenance and process outcomes only; it does not judge proof validity, scientific truth, independent reproduction, or curriculum completion, and it does not modify pull requests.

Human review remains required before a lesson is accepted as verified knowledge.


## W27.73 — P vs NP Gate B3b.5: unary scan per-step stack accounting

- **Work item:** [PR #971](https://github.com/tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture/pull/971), `formal/lean/IMIA/Complexity/SATBinTM2UnaryScan.lean`.
- **Objective:** Prove that one successful unary scan transition decreases the input-stack length by exactly one and increases the frame-counter length by exactly one, deriving both from the existing `satBinUnaryScan_true_step` transition theorem.
- **Baseline:** `50e4b35b9861234dba6e7ceaf71a9d1a29abccdf`; the initial PR commit's parent was this baseline. During repair, `main` advanced to `3da260a278ccc2989751977e9e48132212157654`; the final repair commit includes both the updated mainline and original PR branch as parents.
- **Initial failing PR head:** `e3459c76eb315dcb7321977fee261c142b3e75eb`.
- **Reconciled repair commit:** `70b372beb18ac08751610ff9e85f45326052235a`.
- **Observed failure:** Exact-head CI's retained pre-adversarial sandbox artifact recorded Lean 4.37.1 and a failed build of `IMIA.Complexity.SATBinTM2UnaryScan`. Diagnostics at source lines 98 and 107 were `unexpected token '='; expected ':=', 'where' or '|'`. The sandbox artifact recorded the synthetic PR merge checkout SHA `e132e463688970a860997fc0528c28a016c2498f`; the corresponding PR source head was `e3459c76...`.
- **Root cause:** The theorem types used pipeline notation `|>.length` directly after the structure-field application `.stk stackKey`. Lean rejected the term boundary before proof tactic elaboration. This is a syntax/term-boundary failure, not evidence that the stack-accounting propositions are false.
- **Competing hypotheses:** (1) semantic mismatch in `satBinUnaryScan_true_step`; (2) tactic/simplifier failure; (3) parser ambiguity in the projected stack-length expression. The compiler diagnostics point at the equality token in the theorem type, before either tactic runs, supporting (3).
- **Attempts and rejected approaches:** No machine semantics, theorem proposition, hypothesis, assumption, or tactic strategy was weakened. A tactic rewrite was rejected because it would not address a parser error. Mainline reconciliation preserved the current `satBinUnaryScan_false_step` declaration rather than carrying forward an unnecessary stale name variant.
- **Corrective method:** Parenthesize the projected stack list and then apply `.length`: `((stepAux ...).stk key).length`. Keep the existing `rw [satBinUnaryScan_true_step ...]` and `simp [Function.update ...]` proof strategy.
- **Regression/formal evidence:** The two accounting theorems remain explicit Lean proof obligations. Initial-head CI failed during parsing and retained the pre-adversarial sandbox artifact. The corrected source and mainline reconciliation are committed at `70b372be...`; no post-reconciliation workflow run has yet been observed, so the exact-head Lean build is **NOT YET VERIFIED**.
- **Other CI evidence at initial head:** Python tests/lint, Rust assurance, annotation governance, GUDHI, SymPy, M51 equivalence, ResearchOS assurance, Lean identity obligation, and real Lean replay passed. The main CI, three-language formal job, and canonical polynomial workflow failed because the formal build did not complete. The D5 axiom audit was skipped after the earlier sandbox failure.
- **Adversarial testing:** NOT RUN for these per-transition lemmas; this PR does not claim a full parser or repeated-scan invariant.
- **Independent reproduction:** NOT PERFORMED.
- **Assumptions and limitations:** Both results apply to one successful transition under `hinput : stackState input = true :: rest`. They do not prove the repeated-scan invariant, delimiter reachability after exactly n iterations, suffix preservation across the full run, complete pair framing, a polynomial-time witness, or P ≠ NP.
- **Reusable lesson:** When Lean reports a parser error at a later equality token, inspect the complete expression boundary and parser phase before changing tactics or theorem semantics. Retain the exact failure artifact and distinguish PR head SHA from synthetic pull-request merge SHA. Reconcile stale PR branches against current mainline before accepting a local fix.
- **Outstanding work:** Run exact-head Lean compilation and aggregate `lake build IMIA.PvsNPAssurance IMIA`; run and inspect the D5 declaration-level axiom audit; inspect retained artifacts; then perform applicable adversarial and independent-reproduction review. Do not mark this lesson or PR fully assured until required acceptance evidence passes.
- **Governance state:** FURTHER TESTING / UNDER REVIEW.


### W27.73 follow-up — proof elaboration repair at PR head 3d1cd02f

- **Observed revision:** `3d1cd02f9b52edae8e1308ef0914cb02aa7bd5ec` (PR source head; sandbox checked synthetic merge revision `e5f13a8d8e4450976fc394084468c5f0626e5fe9`).
- **Failure evidence:** GitHub Actions run `52198405891`, job `161414269943`, retained artifact `pre-adversarial-sandbox-e5f13a8d8e4450976fc394084468c5f0626e5fe9` (SHA-256 `51aba3c4c0055abde248005e5ef40aab3428bc844740c03fea7566ac71fd09bc`). Lean 4.37.1 failed to build `IMIA.Complexity.SATBinTM2UnaryScan`: unsolved goals at lines 98 and 109. The remaining goals contained nested `Function.update` applications. Lean's linter reported the supplied `Function.update_self` and `Function.update_of_ne` simp arguments unused. The aggregate Lean build and dependent formal assurance workflows consequently failed; the D5 axiom audit was skipped because the sandbox gate failed.
- **Root cause:** The explicit simp lemma set did not reduce the nested update expression in the target goals. The issue is proof elaboration/simplifier matching, not a change in the TM2 transition semantics or a refutation of the length equalities.
- **Competing hypotheses:** (1) the per-step accounting statements are false; (2) the transition theorem is incorrect; (3) the nested function-update expression is not normalized by the selected explicit simp set. The retained goal state and unused-simp-argument diagnostics support (3); no counterexample to (1) or (2) was produced.
- **Rejected approach:** Retaining the narrow `simp only [Function.update_self, Function.update_of_ne ...]` lists is not justified because Lean explicitly reports those arguments unused and leaves both goals open.
- **Repair committed:** `f6d74cd49ce510f9558b8dee47cd6b51454bae66` changes only the two proof scripts to `simp [Function.update, SATBinStack]`, exposing the update definition and allowing distinct stack constructors to discharge the conditional branches. The theorem statements, hypotheses, machine definition, transition theorem, and semantic scope are unchanged.
- **Regression evidence:** The exact-head CI run after `f6d74cd...` is pending/not yet observed at curriculum-update time. Do not mark the repair verified until the standalone module, aggregate `lake build IMIA`, three-language assurance, and canonical coefficient workflow pass at that exact SHA. Axiom audit, adversarial review, and independent reproduction remain outstanding unless separately evidenced.
- **Reusable lesson:** When Lean's simp linter marks update lemmas unused, inspect the post-rewrite goal and normalize the actual nested update representation; do not assume adding more explicit lemmas is stronger than unfolding the definition with decidable constructor equality. Keep the exact failed goal and artifact digest in the curriculum.
- **Governance:** FURTHER TESTING / UNDER REVIEW. No theorem-strengthening, full repeated-scan invariant, suffix preservation, pair-frame parser, polynomial-time witness, or P vs NP conclusion is claimed.


### W27.73 follow-up — dependent conditional reduction

- **Follow-up source commit:** `166943bfedf8acb25a845843e779994dd22ee99e`; GitHub Actions sandbox used synthetic merge commit `8d323b88d58d75225f9a85d9a7ceb1cb40f98445`.
- **Exact environment:** Lean 4.37.1, Lake 5.0.0, network disabled, 6 GiB memory, 2 CPUs. Sandbox manifest records `exit_status=1`.
- **New failure evidence:** CI run `52199546581`, job `161417925504`, artifact `pre-adversarial-sandbox-8d323b88d58d75225f9a85d9a7ceb1cb40f98445`, SHA-256 `8d087471e6a4ad93a78f6da12835d89d50d7d3c8f3a46888dd450d8c2f0740d1`. At lines 98 and 108, Lean leaves dependent conditionals of the form `if h : stack = stack then ... else ...`. The broad `simp [Function.update]` unfolds the update but does not discharge the dependent conditional. The additional `SATBinStack` simp argument was unused. Thus the prior `simp [Function.update, SATBinStack]` change did not fix the proof.
- **Refined root cause:** The remaining goals require reduction of dependent-if branches after unfolding `Function.update`; ordinary unfolding alone is insufficient.
- **Next repair hypothesis:** Explicitly include `dif_pos` in simplification so the reflexive equality branch is reduced. This is a new hypothesis, not yet verified. The proof statements and transition semantics remain unchanged.
- **New repair commit:** `1fde98415d9fc04c030d8ff1c3b6486da67a339d` changes the two proof scripts to `simp [Function.update, dif_pos]`. Exact-head Lean CI must validate this change. If it fails, inspect the new goal state and use an explicit `change`/case split with a reflexivity proof rather than widening simp indiscriminately.
- **Status:** FURTHER TESTING. No formal proof, aggregate build, adversarial validation, independent reproduction, or P vs NP result is claimed by this attempted correction.



### W27.73 follow-up — explicit reflexive update-key reduction

- **Observed source revision:** `40d53e2edc5e4cf286d49e45c9939be6d1caebbe`; the network-isolated sandbox used synthetic merge commit `90ea1e3850408dcdcb58eef03f272ffd52de70e2`.
- **Failure evidence:** CI canonical-coefficients run `52210528734` / job `161453143413`, and IMIA three-language assurance run `52210528650` / job `161453143600`, both failed while building `IMIA.Complexity.SATBinTM2UnaryScan`. The retained sandbox artifact is `18016731635` (`pre-adversarial-sandbox-90ea1e3850408dcdcb58eef03f272ffd52de70e2`), SHA-256 `255cb04724d3f4df4ae9fd7121b04fcd4d2416c671edae5689dfdeb9e276bb5e`; its manifest records Lean 4.37.1, Lake 5.0.0, network disabled, 6 GiB memory, 2 CPUs, and exit status 1.
- **Exact new diagnosis:** The input-length theorem still leaves the dependent conditional `if h : SATBinStack.input = SATBinStack.input then rest else ...`; the counter-length theorem leaves the analogous `frameCounter = frameCounter` conditional. The attempted `dif_pos` simplifier argument was explicitly reported unused (including at line 110), and Lean reports `dif_pos` deprecated in favor of `dite_eq_left`. Thus the second repair hypothesis also failed; this is not evidence against either accounting statement.
- **Root cause refinement:** Unfolding `Function.update` exposes a dependent conditional whose reflexive key equality is not being discharged by the attempted generic simp-lemma list. The next proof should supply the exact reflexive key equality as a local hypothesis, then simplify the update. This keeps the proof tied to the concrete key being projected.
- **Repair committed for validation:** Commit `74d5b307084cefb07cad28c23c7c3fcb9e054bef` replaces the ineffective `dif_pos` arguments with `hinputKey : SATBinStack.input = SATBinStack.input := rfl` and `hcounterKey : SATBinStack.frameCounter = SATBinStack.frameCounter := rfl`, respectively, before simplifying `Function.update`. The theorem statements, hypotheses, scanner, and transition semantics are unchanged.
- **Verification state:** This is a third proof-repair hypothesis, not yet verified. Require exact-head Lean module build, aggregate `lake build IMIA.PvsNPAssurance IMIA`, D5 declaration-level axiom audit, and downstream formal workflows. Inspect fresh diagnostics if either conditional remains. Rust, Python, and unrelated successful workflows do not substitute for Lean proof acceptance.
- **Reusable lesson:** When a dependent conditional survives unfolding and a proposed simp theorem is reported unused, stop adding generic simp names. Introduce the exact reflexive equality at the projection key and simplify with that local fact; retain the resulting goal state and exact sandbox evidence.
- **Governance:** FURTHER TESTING / UNDER REVIEW. No repeated-scan invariant, suffix preservation, complete pair-frame parser, polynomial-time witness, or P vs NP conclusion is claimed.
