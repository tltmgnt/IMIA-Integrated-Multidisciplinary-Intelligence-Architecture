# IMIA Autonomous Dual-PR Repair Agent

**Implementation increment:** orchestration contract and fail-closed state machine.  
**Targets:** PR #1122 (merged E12 historical baseline) and PR #978 (merged DRAT historical baseline). Neither historical PR is a mutation target.  
**Assurance status:** implementation authored; exact-head CI pending.

## Operating model

The agent runs two isolated target workspaces under one shared policy:

1. Observe repository, PR state, exact head, diffs, workflow runs, job steps, logs, and relevant source contracts.
2. Diagnose each failure independently using TGA-Ω across structural, relational, functional, dependency, temporal, causal, constraint, and epistemic gaps.
3. Produce competing repair hypotheses and a minimal repair plan.
4. Mutate only an open, explicitly eligible target branch. A merged PR is read-only and may only supply regression/provenance evidence.
5. Verify every repair against the exact current head. Stale-head results are rejected.
6. Apply TECT-X gates: accept, reject, revalidate, or escalate. Missing, skipped, inconclusive, or stale evidence never passes.
7. Preserve machine-readable reports and a curriculum/continuity record.

## Target separation

| Target | Role | Scope | Mutation |
|---|---|---|---|
| PR #1122 | Merged historical baseline | Rust/Lean JSON wire-contract differential corpus; E12 executable-path lesson | Prohibited |
| PR #978 | Historical baseline | Merged DRAT checker, DIMACS, RUP/RAT, deletion and independent-checker regression | Prohibited |

Both PRs are immutable historical baselines. Follow-on defects must become separately named open PR targets; this contract does not designate either merged PR as mutable. The targets share orchestration policy but never share evidence or acceptance state.

## Evidence gates

### PR #1122 — merged E12 baseline

- Final PR head: `97c761f321c940a6aa4a6c5eead7951120bb5fa1`.
- Merge commit: `44644dcab38e6d1ea16cfb5096bbdc0a6250bc53`.
- Curriculum lesson commit: `ca44ac877c806f33e86379a2d6cfb5b7bb0be9a9`.
- The E12 case demonstrates that a green Lean library build does not establish that a standalone executable entry point compiles or runs. Reproduce the exact executable path and retain its diagnostic output.
- The repair-head bridge run `52734731864` passed Rust checks, the baseline Lean fixture, and the 20-case corpus at head `f60c6ae...`; this evidence is bound to that stated repair head, not the later merged head or merge commit.
- Rust production Serde wire contract and shared corpus.
- Lean JSON-byte decoder and duplicate-key handling.
- Rust/Lean differential verdict agreement.
- Formal scope and axiom audit.
- Independent clean-checkout reproduction.

### PR #978

- Merged-head and merge-commit provenance.
- DIMACS and DRAT regression tests, including RUP/RAT and deletion cases.
- Independent checker comparison.
- Formal refinement boundary and unresolved proof obligations.

The historical PR's previously successful CI is historical evidence only. It is not proof of general DRAT soundness and does not establish that later repository changes preserve its behavior.

## Historical baseline provenance

- PR #1122 merged at final head `97c761f321c940a6aa4a6c5eead7951120bb5fa1`; merge commit `44644dcab38e6d1ea16cfb5096bbdc0a6250bc53`.
- PR #978 head: `94c51577096e3a07c1ea9e6a74b6762c6874b9a0`; merged as `c2b97f73db20e300e04af3cb2b33ba82c271edea`.
- PR #978 historical CI run `52230609763` passed its listed jobs at the PR head. This does not independently reproduce the merged commit or prove the mathematical correctness of the checker.

## Implementation boundary

The Rust module `autonomous_repair_agent` defines target separation, exact-head evidence binding, phase transitions, and fail-closed governance eligibility. It is an orchestration contract, not yet a fully autonomous GitHub executor. GitHub read/write adapters, durable event storage, bounded repair execution, and independent worker execution remain separate implementation milestones.

A passing CI run is software evidence for its declared scope. It is not a mathematical proof, theorem acceptance, or P-vs-NP result.
