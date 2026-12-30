# IMIA Autonomous Dual-PR Repair Agent

**Implementation increment:** orchestration contract and fail-closed state machine.  
**Targets:** PR #1122 (active repair) and PR #978 (merged historical regression baseline).  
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
| PR #1122 | Active repair target | Rust/Lean JSON wire-contract differential corpus | Allowed only on its open PR branch |
| PR #978 | Historical baseline | Merged DRAT checker, DIMACS, RUP/RAT, deletion and independent-checker regression | Prohibited |

The targets share orchestration policy but never share evidence or acceptance state.

## Evidence gates

### PR #1122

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

## Current observed baseline

- PR #1122 head: `2cecd529be5c8ec40e9237458b3a9994a176304a`.
- PR #1122 dedicated bridge run `52677172416`: Rust Serde job passed; Lean JSON-byte fixture job failed.
- PR #1122 three-language run `52677172488`: Rust and Python jobs passed; Lean fixture execution failed and downstream assurance was skipped.
- PR #978 head: `94c51577096e3a07c1ea9e6a74b6762c6874b9a0`; merged as `c2b97f73db20e300e04af3cb2b33ba82c271edea`.
- PR #978 historical CI run `52230609763` passed its listed jobs at the PR head. This does not independently reproduce the merged commit or prove the mathematical correctness of the checker.

## Implementation boundary

The Rust module `autonomous_repair_agent` defines target separation, exact-head evidence binding, phase transitions, and fail-closed governance eligibility. It is an orchestration contract, not yet a fully autonomous GitHub executor. GitHub read/write adapters, durable event storage, bounded repair execution, and independent worker execution remain separate implementation milestones.

A passing CI run is software evidence for its declared scope. It is not a mathematical proof, theorem acceptance, or P-vs-NP result.
