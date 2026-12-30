# TGA-Ω: Dual-Workstream Autonomous Engineering Agent

## Decision summary

The target is one shared IMIA Ω∞ engineering supervisor operating two concurrent but isolated workstreams:

- **A — PR #1122:** active Rust–Lean JSON differential corpus, decoder behavior, wire-contract consistency, and formal correspondence.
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

## Workstream A — PR #1122

### Frozen baseline

- PR: `1122`
- state: open, draft
- inspected head: `2cecd529be5c8ec40e9237458b3a9994a176304a`
- run `52677172416`: Rust job passed; Lean JSON-byte decoder/shared-fixture job failed.
- run `52677172488`: Rust and Python jobs passed; Lean formal job failed.
- Lean library compilation completed; the failure was in shared JSON fixture execution.
- downstream RAT/DRAT sequence axiom audits were skipped after the earlier Lean step failed.

### Scope and requirements

- Shared JSON corpus case identity and expected outcomes.
- Production Rust DRAT record deserialization.
- Lean JSON-byte decoder semantics.
- Duplicate-field handling before JSON object normalization.
- Integer range, sign, type, tag, malformed-input, and root-shape behavior.
- Rust–Lean wire-contract correspondence.
- Explicit formal theorem and axiom/import audit for any all-input correspondence claim.

### Required repair sequence

1. Re-fetch PR state and confirm the head has not changed.
2. The failing step is now precisely located: job `163022217519`, step 5, “Parse the exact Rust/Python shared fixture bytes in Lean”; the broad workflow also fails at job `163022217416`, step 6, “Execute shared DRAT JSON fixture in Lean”. Full decoded job logs are 682,571,885 bytes and exceed the connector's 67,108,864-byte response limit. The exact fixture identifier, expected/actual result, and runtime diagnostic remain unresolved.
3. Improve workflow diagnostics to emit per-case structured output and bounded failure summaries; do not guess the failure.
4. Identify the smallest failing fixture and compare the exact byte input and expected classification in Rust and Lean.
5. Generate competing repair hypotheses with predicted observations.
6. Implement the smallest repair in an isolated worktree/branch based on the confirmed PR head.
7. Add a regression fixture for the root cause and run all corpus cases.
8. Run Rust, Lean, and relevant broad checks at the new exact head.
9. Independently reproduce from a clean checkout.
10. Audit the actual Lean theorem statements, imports, and axioms before claiming formal correspondence.

### Acceptance boundary

Finite corpus agreement is finite evidence. It is not an all-input parser refinement theorem, database-state simulation theorem, or general DRAT soundness proof.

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
| Full Lean fixture diagnostic missing (#1122) | Causal / epistemic | Critical blocker | Exact failing case, complete step output, exit code |
| Lean shared corpus execution fails (#1122) | Functional | Critical blocker | Regression repair and exact-head pass |
| Full Rust–Lean correspondence not proved (#1122) | Epistemic / dependency | High | Explicit theorem and audited assumptions |
| Independent R25-24 reproduction absent | Relational / epistemic | High | Separate clean-checkout reproduction |
| PR #978 DRAT-specific independent audit not established | Functional / epistemic | High | Independent RUP/RAT/deletion/certificate checks |
| General DRAT formal soundness absent | Epistemic | High | Machine-checked theorem and axiom audit |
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

The typed contract rejects cross-workstream evidence, stale exact-head evidence, historical baselines not marked merged, active PRs marked merged, duplicate references, and acceptance without explicit required gates. Unit tests were authored for these invariants.

**Verification state:** these changes are committed, but no exact-head workflow run or combined status was returned for the latest inspected commit. No local build or test result is claimed. The command and typed contracts remain unverified until CI executes.

The next highest-value increments are durable concurrent task scheduling and workspace isolation, followed by exact-head GitHub diagnostics and bounded failure extraction. The PR #1122 Lean fixture failure remains unresolved. PR #978 remains a merged historical baseline.

Do not mark the system 10/10 until concurrent task isolation, crash recovery, exact-head diagnostics, sandboxed patch execution, independent reproduction, and per-workstream TECT-X decisions have all been exercised end-to-end.
