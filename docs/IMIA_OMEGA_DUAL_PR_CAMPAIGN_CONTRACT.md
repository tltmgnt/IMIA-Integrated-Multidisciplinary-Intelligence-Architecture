# IMIA Ω∞ Dual-PR Campaign Contract

## Purpose

This campaign keeps two related but non-interchangeable engineering workstreams under one coordinator:

- **PR #1122 — completed historical baseline:** the R25-24 shared Rust/Lean adversarial JSON differential corpus; merged at head `97c761f321c940a6aa4a6c5eead7951120bb5fa1` with merge commit `44644dcab38e6d1ea16cfb5096bbdc0a6250bc53`.
- **PR #978 — historical baseline:** the merged Rust DRAT certificate checker. It is closed and merged; it is not an open repair target.

The machine-readable campaign instance is
`tools/imia-engineering-agent/campaigns/omega-dual-pr-1122-978.json`.
Its structure is defined by
`tools/imia-engineering-agent/schemas/dual_pr_campaign.schema.json`.

## Non-negotiable isolation rules

1. Each workstream has its own task identity, exact commit, requirements, failure record, evidence ledger, and TECT-X decision.
2. Evidence is never transferable between workstreams. Passing Rust checks for #1122 cannot satisfy a DRAT semantic audit for #978.
3. A historical merged PR is immutable campaign input. Do not push to its branch, reopen it, or rewrite its history. New defects become new branches and pull requests.
4. `NOT_ESTABLISHED`, `PENDING`, missing, skipped, cancelled, and inaccessible evidence are not PASS.
5. A green workflow is evidence only for the jobs and claims it actually executed. It is not a mathematical proof or independent reproduction.
6. No merge, approval, close, release, or protected-setting change is delegated to the agent. Human authorization remains mandatory.

## Coordinator lifecycle

For each workstream independently:

```text
DISCOVER
  -> PIN_EXACT_HEAD
  -> CAPTURE_BASELINE
  -> MODEL_REQUIREMENTS_AND_EVENTUALITIES
  -> REPRODUCE_FAILURE
  -> ROOT_CAUSE_WITH_EVIDENCE
  -> COMPARE_REPAIR_HYPOTHESES
  -> REVIEW_SCOPED_PATCH
  -> APPLY_PATCH
  -> TARGETED_REGRESSION
  -> FULL_EXACT_HEAD_CI
  -> ADVERSARIAL_AND_RECOVERY
  -> INDEPENDENT_REPRODUCTION
  -> FORMAL_AND_ASSUMPTION_AUDIT
  -> EVIDENCE_MANIFEST
  -> TECT_X_DECISION
```

A coordinator may schedule both workstreams concurrently, but may not share their evidence or skip a gate. Each transition is bound to the exact commit being evaluated. Any new commit invalidates prior exact-head acceptance evidence until rerun.

## PR #1122 — completed merge prerequisite

PR #1122 is closed and merged. Its final PR head is
`97c761f321c940a6aa4a6c5eead7951120bb5fa1`; GitHub merge commit is
`44644dcab38e6d1ea16cfb5096bbdc0a6250bc53`. The merge commit has parents
`efbd910970ec2b86a83b09d566a44c00ff2a1b26` (the mainline head at merge) and
`97c761f321c940a6aa4a6c5eead7951120bb5fa1` (the PR head). This satisfies the
explicit prerequisite that #1122 be repaired and merged before #1135 acceptance.

### Root cause and repair

The exact fixture diagnostic was recovered from pre-repair run `52734649563`,
job `163212555902`: Lean 4.37.1 rejected the reserved identifier
`variables` at `DRATWireJsonDecoder.lean:172:5` with `unexpected token 'variables'`.
The library build had passed because it did not compile the separate
`lean --run` entry point. The minimal source repair renamed the local binding
to `variableCount`; decoder semantics and corpus expectations were unchanged.

### Exact-head evidence at merged PR head

- Rust production wire contract and differential tests: PASS, run `52736261401`, job `163218033902`.
- Lean JSON-byte decoder: PASS, run `52736261401`, job `163218034332`; R25-23 baseline passed and all 20 R25-24 cases passed.
- Rust independent-review contract, formatting, and Clippy: PASS, run `52736261480`, job `163218035038`.
- Python adapter lint and tests: PASS, run `52736261480`, job `163218035052`.
- Lean formal build, fixture execution, RAT adversarial fixture compilation, and theorem/sequence axiom audits: PASS, run `52736261480`, job `163218034587`.
- Independent clean-checkout R25-24 reproduction: PASS, run `52736261553`, job `163218034541`; artifact `18235670028`, archive digest `sha256:64c22f6977c8196666ed645e079fee9ad92003ed91af20d8bb4516c044b3a78a`. The internal SHA256 manifest was downloaded and verified.
- Exact-head check inventory at `97c761f...`: 27/27 checks passed.

### Assurance boundary and residual obligations

The 20-case corpus is finite differential evidence, not an all-input Rust-to-Lean parser refinement theorem. The formal refinement gate therefore remains `NOT_ESTABLISHED`. The clean-checkout reproduction reruns the same implementations in a separate hosted runner; it is not an independently implemented semantic oracle. PR #978's DRAT semantic audit and general soundness proof remain separate, non-blocking research obligations unless the campaign makes those claims.

The original Lean failure, rejected hypotheses, minimal repair, evidence-path failure in the first reproduction attempt, and corrected clean-checkout evidence are preserved in curriculum module E12. A post-merge curriculum update commit on the old #1122 branch was not part of the merge commit; it is carried forward in this campaign PR's curriculum update.

## PR #978 acceptance gates

PR #978 is closed and merged. The live PR metadata identifies merge commit
`c2b97f73db20e300e04af3cb2b33ba82c271edea`.

The historical implementation is a finite executable DRAT certificate checker. Follow-on audit work should independently examine:

- RUP and RAT addition semantics;
- clause deletion semantics, including absent-clause cases;
- DIMACS literal range and malformed/truncated input handling;
- final empty-clause derivation and source-byte digest binding;
- correspondence between the executable checker and any Lean formalization;
- assumptions and dependencies of any claimed independent checker.

The merged PR description explicitly limits the result: it does not establish general solver correctness, arbitrary UNSAT claims, polynomial-time SAT solving, or P-vs-NP. No general DRAT soundness claim is permitted without a completed formal proof and assumption audit.

## TGA-Ω gap register

| Gap | Why it matters | Closure evidence |
|---|---|---|
| Complete Lean failure diagnostics (#1122) | No defensible root cause or targeted repair without the actual failure | Full failing job output, exact job/step, exit code, retained artifact |
| Exact-head Lean corpus pass (#1122) | Current corpus execution fails | Rerun all Lean fixture cases at a pinned new head |
| Independent corpus reproduction (#1122) | Same-path CI is not independent | Separate clean checkout, documented environment and command, retained output |
| Rust/Lean refinement (#1122) | Finite corpus agreement is not all-input equivalence | Explicit theorem, proof build, axiom/import audit |
| Branch integration (#1122) | Divergence may conceal conflicts and regressions | Reviewed integration strategy and complete CI on resulting head |
| Independent DRAT semantics audit (#978) | Merged tests alone do not establish checker correctness | Distinct reference checker or formal specification with adversarial comparison |
| Formal DRAT soundness (#978) | Executable finite checks are not a general theorem | Machine-checked theorem and audited assumptions |
| Executable coordinator | Manifest alone does not schedule or execute workers | Tested Rust orchestration command with durable task creation, isolation, recovery, and failure injection |
| GitHub diagnostics adapter | Manual log retrieval is a bottleneck | Read-only adapter returning exact PR/head/run/job/step and bounded complete diagnostics |
| Sandboxed patch and verification workers | Reasoning adapter currently does not perform controlled autonomous edits | Path-scoped sandbox, resource limits, recorded patch diff, reproducible commands, explicit write authorization |
| Independent worker | Logical roles do not imply independence | Separate execution identity/environment and documented shared-dependency disclosure |

## What this increment does—and does not—implement

This increment adds a versioned JSON Schema and a campaign instance containing the two workstreams, their exact PR head and merge-commit identities, evidence references, and fail-closed global gates. The typed Rust contract now requires a valid merge commit SHA for every historical merged baseline and supports explicit non-required research gates so finite engineering acceptance is not conflated with unclaimed formal theorems.

It does **not** yet perform full JSON Schema validation in the Rust CLI, retrieve and authenticate evidence artifacts, poll GitHub, schedule durable concurrent workers, extract all diagnostics automatically, apply sandboxed patches, or make automated TECT-X decisions. Those remain implementation gates, not capabilities to assume from this document.

## Release criteria for a genuinely production-grade agent

Do not score the system 10/10 until all of the following are demonstrated on a clean checkout:

1. The Rust CLI validates this schema and rejects malformed, stale, cross-linked, or contradictory campaign records.
2. A coordinator creates and resumes two independent durable task journals without cross-contamination.
3. The GitHub adapter pins PR head SHA and captures complete run/job/step diagnostics with pagination and bounded output.
4. Every patch is applied in a path-allowlisted, resource-limited workspace and is diff-audited before execution.
5. Every command records exact argv, environment fingerprint, start/end time, exit code, stdout/stderr artifact hashes, and tested commit.
6. Failure injection covers interrupted writes, stale heads, duplicate events, replay, concurrent updates, missing logs, and worker crashes.
7. Independent reproduction uses a genuinely separate environment and discloses shared dependencies.
8. Lean theorem and axiom audits are machine-readable; no finite test is relabeled as a proof.
9. Evidence artifacts are authenticated or their trust limitations are explicit; a hash alone is not provenance.
10. Human approval is required for consequential repository actions, and the agent cannot self-approve its own evidence.

A score of 10/10 is a release decision backed by these demonstrations—not a design aspiration or a passing unit-test count.
