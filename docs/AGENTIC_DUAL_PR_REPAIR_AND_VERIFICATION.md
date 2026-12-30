# IMIA Ω — Agentic Dual-PR Repair and Verification Controller

**Status:** process contract and first Rust state/evidence contracts implemented on a dedicated branch; tests and CI verification pending. Persistent autonomous repair and provider-backed model execution are NOT IMPLEMENTED.
**Targets:** PR #1122 (active Rust/Lean differential corpus) and PR #978 (merged DRAT checker; regression/assurance baseline).
**Control model:** TGA-Ω diagnosis → ResearchOS repair planning → bounded execution → exact-head verification → TECT-X decision.

## 1. Mission and scope isolation

The controller coordinates two work items through shared orchestration but never conflates their acceptance criteria.

| Work item | Repository state | Primary scope | Acceptance boundary |
|---|---|---|---|
| PR #1122 | Open, draft, unmerged at inspected head `2cecd529be5c8ec40e9237458b3a9994a176304a` | Production Rust Serde wire contract and finite shared Rust/Lean JSON corpus | Exact-head Rust and Lean execution, semantic case agreement, axiom audit, independent clean-checkout reproduction |
| PR #978 | Closed, merged; head `94c51577096e3a07c1ea9e6a74b6762c6874b9a0`; merge commit `c2b97f73db20e300e04af3cb2b33ba82c271edea` | DRAT checker, DIMACS binding, RUP/RAT, deletion and final empty-clause semantics | Historical regression, independent checker comparison and formal/semantic limitations; never push to or rewrite the merged PR |

A shared infrastructure check may support both work items, but evidence is reusable only when its artifact explicitly binds to the target commit, scope, test command, toolchain and expected contract.

## 2. Agent topology

1. **GitHub Observer** — read-only PR, branch, commit, changed-file, workflow, job, step, artifact and log collection.
2. **Exact-Head Sentinel** — rejects stale evidence; records full 40-hex SHA and verifies that each run's `head_sha` equals the inspected PR head.
3. **TGA-Ω Analyzer** — maps requirements to source files, tests, workflows, formal declarations and evidence; reports structural, relational, functional, dependency, temporal, causal, constraint and epistemic gaps. Unknown remains UNKNOWN.
4. **ResearchOS Hypothesis Planner** — generates competing root-cause hypotheses, cites observed evidence for each, records rejected hypotheses and chooses the smallest justified repair.
5. **Sandbox Repair Executor** — applies an allowlisted patch on an isolated branch/worktree; never edits protected branches or the merged PR #978. It must produce a diff and regression tests.
6. **Verification Executor** — runs focused tests, formatting, lint, builds, adversarial tests, formal checks and independent reference checks. Each result is a separate immutable evidence record.
7. **Evidence Ledger** — records source SHA, patch SHA, command, toolchain, environment, exit code, artifact digest, scope, limitations and reproduction identity.
8. **TECT-X Governor** — returns ACCEPT_FOR_REVIEW, REJECT, REVALIDATE or ESCALATE. It cannot merge, approve, promote theorem claims or mutate authoritative registries.
9. **Curriculum Recorder** — records failure, root cause, failed hypotheses, repair, exact-head evidence, scope limits and reusable lessons only after evidence exists.

## 3. Execution state machine

`DISCOVERED → BASELINED → DIAGNOSED → PLAN_APPROVED → PATCHED → FOCUSED_TESTED → EXACT_HEAD_CI → INDEPENDENTLY_REPRODUCED → GOVERNANCE_REVIEW`

Allowed terminal decisions:
- `ACCEPT_FOR_REVIEW`: all configured acceptance gates pass; human review remains required.
- `REJECT`: a reproducible defect or contract violation remains.
- `REVALIDATE`: evidence is stale, incomplete, mismatched or invalidated by a new commit.
- `ESCALATE`: ambiguous semantics, security-sensitive behavior, theorem-level claims, missing authorization or unresolved conflicting evidence.

No state transition is inferred from a green workflow badge alone. A workflow can pass while a particular semantic or formal obligation remains untested.

## 4. Work item plans

### PR #1122 — R25-24 Rust/Lean JSON differential corpus

**Observed baseline:** At inspected head `2cecd529be5c8ec40e9237458b3a9994a176304a`, Rust wire-contract and differential tests passed in run `52677172416` (job `163022218687`). The Lean JSON-byte fixture step failed in job `163022217519`. In the broader run `52677172488`, Rust and Python jobs passed; the Lean formal job failed at shared DRAT JSON fixture execution, so subsequent RAT axiom and semantic fixture steps were skipped. A retained 4.96 MB Lean library build diagnostic artifact proves the aggregate library build completed, but it does not contain the fixture-step failure output and is not evidence that the fixture passed.

**Required agent actions:**
1. Capture the exact failed Lean fixture output using a bounded, targeted diagnostic step (do not download unbounded multi-hundred-MB logs).
2. Reduce the failing corpus case to a minimal reproducer and classify it as decoder bug, corpus expectation bug, fixture transport/quoting bug, or workflow invocation bug.
3. Compare Rust and Lean verdicts case-by-case, retaining case IDs and raw input bytes.
4. Review duplicate-key detection, JSON string escaping, object boundaries, numeric syntax and field-name occurrences. The existing lexical duplicate-key guard is a risk area: validate it against escaped strings and nested/adjacent objects before treating it as robust.
5. Patch only the demonstrated root cause; add a regression case.
6. Re-run exact-head Rust and Lean jobs, RAT preservation axiom audit, semantic adversarial fixtures and DRAT sequence axiom audit.
7. Independently reproduce from a clean checkout at the exact final SHA.

**Not established:** all-input Serde-to-Lean refinement, CNF byte correspondence, DRAT database-state simulation, general DRAT soundness or a P-vs-NP result.

### PR #978 — merged DRAT checker regression target

**Observed baseline:** PR #978 is merged. Its head `94c51577096e3a07c1ea9e6a74b6762c6874b9a0` had CI run `52230609763` and related Rust/C++ differential and formal checks passing in the returned workflow inventory. This is historical evidence at that head, not a current rerun on the merge commit. The PR's own description explicitly limits the implementation to finite executable certificate checking.

**Required agent actions:**
1. Resolve the merge commit and inspect the actual merged tree before defining current regression tests.
2. Run `cargo fmt --all -- --check`, `cargo test --lib`, `cargo clippy --all-targets -- -D warnings`, targeted DRAT tests and pinned independent DRAT checker comparisons on the merge commit.
3. Verify DIMACS variable bounds independently of clause-deletion semantics.
4. Include LF and CRLF byte fixtures, multiple records per line where supported, comments, truncated records, malformed integers, zero literals, positive/negative out-of-range literals, absent-clause deletion and repeated deletion.
5. Audit RUP/RAT and deletion semantics against a trusted independent implementation; retain counterexamples and disagreements.
6. Keep formal refinement and checker soundness as separate theorem obligations; do not infer either from executable test success.

**Protection:** PR #978 is historical and immutable for this agent. Any newly discovered defect must be fixed on a new branch and submitted as a new PR referencing the merged implementation.

## 5. Evidence record contract

Each check record must contain:
- schema and unique evidence ID;
- repository, PR/work-item ID, branch and exact source commit;
- workflow run ID, job ID, attempt and URL when applicable;
- command and exit status;
- toolchain and environment identity;
- start/end timestamps;
- artifact locator and SHA-256 digest;
- tested requirement/case IDs;
- outcome: PASS, FAIL, INCONCLUSIVE, NOT_RUN or BLOCKED;
- independent reproduction identity/status;
- limitations and provenance.

A missing field cannot be silently defaulted to success. NOT_RUN, INCONCLUSIVE and BLOCKED are not PASS. Evidence from another SHA is historical context only.

## 6. Safety and authorization

The agent may read repository state, create isolated branches, author candidate patches, run bounded checks and open draft PRs when explicitly configured. It must not merge, approve, close, force-push, rebase, delete branches, change branch protection, modify trusted-key registries, promote mathematical claims or execute physical experiments without a separate explicit authorization gate. Human approval is required for consequential actions.

## 7. Implementation boundary and next engineering increments

This branch establishes the shared process contract and A1 Rust state/evidence contracts. The A1 module has regression tests authored, but exact-head CI has not yet verified them. It does not yet provide a persistent agent runtime, model/provider integration, GitHub event listener, sandbox executor, durable database, scheduler or autonomous patch generation. Remaining increments:

- [x] **A1:** typed Rust task/evidence/state contracts and fail-closed transition tests authored; exact-head CI pending.
- [ ] **A2:** GitHub read-only observer with exact-head binding.
- [ ] **A3:** TGA-Ω requirement-to-evidence graph and gap report.
- [ ] **A4:** competing repair hypothesis schema and evidence-backed plan validator.
- [ ] **A5:** isolated patch executor with explicit path/command allowlists.
- [ ] **A6:** test runner and immutable evidence artifact writer.
- [ ] **A7:** independent reproduction worker and discrepancy capture.
- [ ] **A8:** TECT-X policy engine and human approval boundary.
- [ ] **A9:** curriculum/continuity writer and end-to-end fault-injection campaign.

The first operational milestone is not “autonomous repair complete.” It is a read-only agent that can correctly discover both PR states, bind every check to exact commits, and emit an auditable TGA-Ω gap report without changing repository state.
