# TGA-Ω: Dual-Workstream Autonomous Engineering Agent

## Decision summary

The target is one shared IMIA Ω∞ engineering supervisor operating two concurrent but isolated workstreams:

- **A — PR #1122:** completed and merged R25-24 Rust–Lean JSON differential-corpus repair; final PR head `97c761f321c940a6aa4a6c5eead7951120bb5fa1`, merge commit `44644dcab38e6d1ea16cfb5096bbdc0a6250bc53`. It is now an immutable historical baseline.
- **B — PR #978:** historical merged DRAT checker baseline. PR #978 is closed and merged; never push to, reopen, rebase, or rewrite its historical branch. New defects must be handled in a new follow-on branch/PR.
- **C — shared infrastructure:** supervisor, durable task/event persistence, TGA-Ω analysis, ResearchOS Ω planning, artifact and evidence contracts, curriculum, and TECT-X governance.
- **D — independent auditor:** separate clean-checkout execution and adversarial challenge. A distinct role name is not sufficient to establish independence; execution identity, workspace, environment, and shared dependencies must be recorded.

This document is an architecture and gap assessment. It is not evidence that the complete autonomous system is already implemented.

## Existing foundation to extend

The existing `rust/independent_review` crate is the shared assurance substrate. It already exposes:

- dossier and artifact contracts;
- review assignment and lifecycle transitions;
- reproduction records that distinguish execution replay from mathematical assessment;
- evidence-certificate verification;
- three-language assurance manifest validation;
- commit-bound source inventory and independent inventory verification;
- ALR evidence validation.

The existing `tools/imia-engineering-agent` is the supervisor seed. It already provides repository audit, task journals with hash-chained events, commit-bound evidence records, governance transitions, an external reasoner adapter, and a constrained command allowlist.

**Integration rule:** the supervisor should call and extend these contracts. Do not introduce a parallel independent-review database, second certificate format, or disconnected evidence ledger. Add workstream identity and task isolation to the existing contract model, preserving backward compatibility and versioning any incompatible schema change.

## TGA-Ω system boundary

Model the current topology as:

```text
S_t = {
  supervisor,
  durable_queue,
  workstream_A,
  workstream_B,
  shared_services,
  independent_auditor,
  evidence_contracts,
  TECT_X,
  human_release_gate
}
```

Target topology `S*` adds reliable autonomous operation, not just additional documentation:

- recoverable supervisor and worker leases;
- isolated workspaces and per-workstream journals;
- exact-head GitHub diagnostics;
- reproducible, resource-limited command execution;
- repair hypotheses and patch provenance;
- independent reproduction;
- formal-assumption inventory;
- cryptographically authenticated provenance where identity is claimed;
- fail-closed TECT-X decisions.

TGA-Ω dimensions assessed:

1. **Structural:** required agents, services, data stores, and authority boundaries exist.
2. **Relational:** each worker is bound to the right PR, commit, task, and evidence ledger.
3. **Functional:** the agent actually performs discovery, diagnosis, repair, and verification.
4. **Dependency:** shared libraries, toolchains, and cross-language contracts are pinned and audited.
5. **Temporal:** stale-head checks, leases, deadlines, retries, and event ordering are correct.
6. **Causal:** failures can be traced to observed steps and minimal reproductions.
7. **Constraint:** permissions, resource budgets, path allowlists, and human gates are enforced.
8. **Epistemic:** implementation, test, independent reproduction, formal proof, and governance states remain distinct.

No numeric gap score is assigned without a calibrated metric and measured observations. Current gap severity is stated categorically.

## Workstream A — PR #1122: completed historical baseline

### Final merged identity

- PR: `1122`
- state: closed and merged
- final PR head: `97c761f321c940a6aa4a6c5eead7951120bb5fa1`
- merge commit: `44644dcab38e6d1ea16cfb5096bbdc0a6250bc53`
- merge parents: mainline `efbd910970ec2b86a83b09d566a44c00ff2a1b26`; PR head `97c761f321c940a6aa4a6c5eead7951120bb5fa1`.

The #1122 merge is an explicit prerequisite for PR #1135 and is now satisfied. Do not push to or rewrite the merged PR history. New defects must become follow-on work.

### Observed failure and root cause

Pre-repair run `52734649563`, job `163212555902`, reported at
`DRATWireJsonDecoder.lean:172:5`: `unexpected token 'variables'` under Lean 4.37.1.
The Lean library build passed because it did not compile the separate
`lean --run` executable entry point. The minimal repair renamed the local
binding to `variableCount` without changing decoder semantics or corpus
expectations.

The workflow diagnostic instrumentation split the R25-23 baseline and R25-24
corpus into distinct steps and bounded build output. A first clean-checkout
reproduction then exposed an evidence-writer path error after the Rust tests
and both Lean fixture commands had passed. The workflow was corrected to write
through `$GITHUB_WORKSPACE`.

### Verified finite evidence at the merged head

- Rust formatting, production wire-contract tests, and differential tests: PASS.
- Lean library build, R25-23 baseline, and all 20 R25-24 differential cases: PASS.
- Rust independent-review contract, formatting, and Clippy: PASS.
- Python adapter lint and tests: PASS.
- Lean formal build, RAT adversarial fixture compilation, and relevant axiom audits: PASS.
- Separate clean-checkout R25-24 execution: PASS; artifact `18235670028`, archive digest `sha256:64c22f6977c8196666ed645e079fee9ad92003ed91af20d8bb4516c044b3a78a`. Its internal SHA256 manifest was verified.
- Exact-head GitHub checks: 27/27 passed on `97c761f...`.

### Formal and epistemic boundary

The 20-case corpus and clean-checkout execution are finite differential/reproduction evidence only. They do not prove all-input Rust-to-Lean parser refinement, CNF-byte correspondence, DRAT database-state simulation, or general DRAT soundness. The refinement theorem remains NOT_ESTABLISHED. The clean-checkout run re-executes the same implementations; it is not a separate semantic implementation.

## Workstream B — PR #978

### Historical baseline

- PR: `978`
- state: closed and merged
- PR head: `94c51577096e3a07c1ea9e6a74b6762c6874b9a0`
- merge commit: `c2b97f73db20e300e04af3cb2b33ba82c271edea`

PR #978 is not an active repair branch. It must be preserved as a historical baseline. New repairs are follow-on changes based on current main, with explicit links to the historical behavior and regressions.

### Scope and requirements

- DIMACS tokenization and source-byte semantics.
- Variable-count and signed-literal bounds.
- Zero, malformed, truncated, and out-of-range literals.
- DRAT record parsing and line boundaries.
- RUP addition semantics.
- RAT pivot and resolvent obligations.
- Clause deletion semantics, including absent clauses.
- Empty-clause derivation and terminal acceptance.
- Exact DIMACS byte digest binding.
- Independent certificate checking and formal soundness obligations.

### Verification sequence

1. Build a regression suite against the merged implementation on a clean checkout.
2. Preserve historical fixtures and add adversarial cases without silently changing expected behavior.
3. Compare RUP/RAT and deletion semantics against a separately implemented reference checker or formal specification.
4. Test malformed and boundary DIMACS inputs independently of DRAT trace parsing.
5. Verify certificate/source digest binding and mutation rejection.
6. Audit Lean formalization, theorem statements, imports, and axioms.
7. Any source repair must be a new follow-on PR with its own exact-head evidence.

### CI evidence caution

A successful workflow is attributable only to the jobs it actually ran. Workflow run `52230609763` was inspected; its listed jobs include Lean formal checks, GUDHI/SymPy/SageMath references, annotation governance, and a Rust assurance core. The listed job names do not by themselves establish a DRAT-specific independent certificate verification. Treat DRAT-specific coverage as pending until a job or artifact directly demonstrates it.

### Acceptance boundary

A passing finite certificate checker test suite does not prove general DRAT soundness. Independent executable agreement is not a formal theorem. These are separate gates.

## Shared supervisor and concurrent execution

The supervisor owns campaign coordination, not mathematical truth.

### Durable task model

Each workstream task must contain:

- immutable task ID and workstream ID;
- PR number and observed PR state;
- base SHA and exact source/head SHA;
- task schema version;
- requirement and eventuality IDs;
- repair hypotheses and selected rationale;
- worker lease, attempt number, budget, and cancellation state;
- event sequence and predecessor digest;
- evidence references and artifact digests;
- current TECT-X state and decision rationale.

The journal is append-only and hash-chained. Hash chaining detects accidental or unsophisticated alteration; it does not authenticate the writer. Use signed attestations and a trust registry where actor identity is material.

### Workspace isolation

Use separate checkouts/worktrees and separate task roots:

```text
campaigns/omega-dual/
  shared/
    schemas/
    toolchain-locks/
    policy/
    curriculum/
  workstreams/
    pr-1122/
      workspace/
      task/
      evidence/
      artifacts/
      repair-plan/
    pr-978-baseline/
      workspace/
      task/
      evidence/
      artifacts/
      repair-plan/
  independent-auditor/
    clean-checkouts/
    task/
    evidence/
    artifacts/
```

The PR #978 workspace is a read-only historical checkout unless a new follow-on branch is explicitly created. It is never a write target for PR #978 itself.

### Worker protocol

Each worker receives a signed/hashed task envelope containing workstream ID, exact commit, allowed paths, permitted commands, budget, and required outputs. Before each write or execution:

- confirm the current checkout SHA equals the task SHA;
- verify the task lease is current;
- verify the path and command allowlists;
- reject symlink/path traversal and untrusted command composition;
- capture stdout, stderr, exit code, environment fingerprint, and artifact hashes;
- append an event before advancing state.

On resume, the supervisor re-fetches the PR head and validates journal continuity. If the remote head changed, the task is marked stale and must be re-baselined. Stale evidence is never silently rebound to the new head.

### Shared infrastructure

Shared components are built once and versioned: GitHub adapter, artifact store, event journal, schema contracts, toolchain images, diagnostics normalizer, curriculum exporter, and TECT-X policy engine. Each workstream records the exact shared-component version and dependency digests used.

No shared component can write into another workstream's evidence directory or satisfy its gates.

## TECT-X gates

Each workstream independently receives one of:

- `ACCEPT`: all required evidence gates pass at the exact commit, with authorized human release approval where required.
- `REJECT`: a required claim or artifact is disproved or invalid.
- `REVALIDATE`: evidence is stale, incomplete, or invalidated by a source/dependency change.
- `ESCALATE`: a genuine blocker, authority boundary, ambiguity, or unresolved contradiction requires human decision.

The supervisor may continue permitted analysis and testing after an `ESCALATE`, but may not cross the blocked authorization boundary.

Evidence classes must remain distinct:

```text
IMPLEMENTED
TESTED
EXACT_HEAD_CI_PASSED
INDEPENDENTLY_REPRODUCED
FORMALLY_VERIFIED
HUMAN_REVIEWED
TECT_X_ACCEPTED
```

None implies the next.

## TGA-Ω gap register

| Gap | Dimension | Severity | Closure evidence |
|---|---|---|---|
| Lean fixture root cause (#1122) | Causal / epistemic | Closed for finite repair scope | Exact diagnostic in run 52734649563/job 163212555902; reserved identifier renamed to variableCount |
| Lean shared corpus execution (#1122) | Functional | Closed for finite corpus scope | Exact merged-head Lean fixture pass, run 52736261401/job 163218034332 |
| Full Rust–Lean correspondence not proved (#1122) | Epistemic / dependency | Open research obligation, not a finite-merge blocker | Explicit theorem and audited assumptions |
| Independent R25-24 reproduction (#1122) | Relational / epistemic | Closed for clean-checkout execution scope | Run 52736261553/job 163218034541 and hash-verified artifact 18235670028 |
| PR #978 DRAT-specific independent audit not established | Functional / epistemic | Open research obligation | Independent RUP/RAT/deletion/certificate checks |
| General DRAT formal soundness absent | Epistemic | Open research obligation | Machine-checked theorem and axiom audit |
| Supervisor lacks dual-workstream orchestration | Structural / functional | Critical | Executable queue, concurrent workers, task isolation |
| Existing independent-review integration incomplete | Relational / dependency | High | Supervisor calls shared crate contracts; no duplicate ledger |
| GitHub adapter lacks demonstrated complete diagnostic retrieval | Functional / temporal | High | Exact-head PR/run/job/step adapter with bounded complete logs |
| Sandboxed patch execution absent | Constraint / security | Critical | Path-scoped isolated worker and adversarial security tests |
| Crash/replay/recovery behavior not demonstrated end-to-end | Temporal / structural | High | Failure-injection and resume tests |
| Independent auditor not operationally separated | Relational / epistemic | High | Separate identity/environment and dependency disclosure |
| Provenance authentication incomplete | Epistemic / constraint | High | Signed attestations and trust/revocation checks |
| Curriculum integration not automated end-to-end | Temporal / epistemic | Medium | Evidence-bound curriculum export and regression tests |

## Implementation sequence

### Increment 1 — contract integration
- Extend `rust/independent_review` with versioned campaign/workstream identity and cross-workstream evidence-isolation validation.
- Add tests for mismatched workstream, commit, task, and evidence references.
- Preserve current review/certificate APIs.

### Increment 2 — durable concurrent supervisor
- Add a coordinator process and durable queue.
- Create isolated task journals and workspaces.
- Add leases, bounded retries, cancellation, crash recovery, and stale-head rejection.
- Prove isolation under concurrent and replay tests.

### Increment 3 — read-only GitHub adapter
- Discover PR metadata and exact head.
- Fetch workflow runs, jobs, steps, logs, and artifacts.
- Normalize diagnostic records without dropping source identifiers.
- Handle missing, oversized, and paginated outputs explicitly.

### Increment 4 — failure diagnosis and repair planning
- Build requirement-to-eventuality maps per workstream.
- Identify earliest failing step and minimal reproducer.
- Store competing hypotheses and discriminating tests.
- Require root-cause evidence before patch generation.

### Increment 5 — scoped patch and verification workers
- Isolated worktrees, path allowlists, command allowlists, resource budgets.
- Reviewable patch diff and exact command capture.
- Targeted tests, full exact-head CI, adversarial and recovery tests.

### Increment 6 — independent audit
- Separate clean checkout and environment.
- Distinct implementation or formal specification where feasible.
- Record independence limits and shared dependencies.
- No self-certification by the repair worker.

### Increment 7 — TECT-X and curriculum
- Enforce per-workstream acceptance.
- Export exact evidence, failures, hypotheses, corrections, and lessons into curriculum.
- Human-governed release gate for consequential actions.

## Implemented increment and remaining release decision

The current PR #1135 branch now contains an initial executable integration:

- `rust/independent_review/src/campaign.rs`: typed workstream, evidence, gate, and decision contracts.
- `rust/independent_review/src/lib.rs`: exports the campaign module.
- `tools/imia-engineering-agent/src/campaign.rs`: adapts the JSON campaign manifest to the shared typed contracts.
- `tools/imia-engineering-agent/src/main.rs`: exposes the `campaign-audit` CLI command.
- `tools/imia-engineering-agent/Cargo.toml`: links the agent to the existing independent-review crate.

The typed contract rejects cross-workstream evidence, stale exact-head evidence, historical baselines without an actual merge commit identity, active PRs marked merged, duplicate references, and acceptance without explicit required gates. The manifest schema and adapter now support explicit `required: false` research obligations so unclaimed refinement/soundness theorems remain visible without silently blocking finite engineering acceptance.

**Verification state:** these #1135 follow-up changes are committed but have not yet passed exact-head CI at the latest #1135 commit. No build/test success is claimed until the current PR checks complete. The campaign manifest records PR #1122's actual merged head and merge commit, exact CI evidence, root-cause diagnostic, and clean-checkout artifact. PR #978 remains a separate historical baseline.

The next highest-value increments are full schema/CLI parity and artifact-reference verification, followed by durable concurrent task scheduling and workspace isolation. The #1122 fixture failure is resolved for the finite R25-24 scope; all-input refinement and general DRAT soundness remain unproved.

Do not mark the system 10/10 until concurrent task isolation, crash recovery, exact-head diagnostics, sandboxed patch execution, independent reproduction, and per-workstream TECT-X decisions have all been exercised end-to-end.
