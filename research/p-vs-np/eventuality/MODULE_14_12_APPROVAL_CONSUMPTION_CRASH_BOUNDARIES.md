# Module 14.12 — Approval Consumption Crash-Boundary Verification

**Status: IMPLEMENTED — EXACT-HEAD PR WORKFLOWS PASSED**

## Objective

Exercise the durable approval consumption boundary under injected process interruptions. The durable SQLite guard and the ApprovalRegistry's in-memory projection are separate state holders; the tests make their ordering and recovery behavior explicit.

## Fault-injection cases

1. **Failure before durable commit:** the guard raises before inserting a receipt. The verified lookup remains absent, the in-memory approval remains ISSUED, and a restarted registry can consume it.
2. **Failure immediately after durable commit:** the guard commits the consumption receipt and then raises before returning to ApprovalRegistry. The current process still projects ISSUED, but verified durable lookup proves consumption. A restarted registry cannot consume the approval again.

## Invariant

`DurableConsumption(approval_id) = true` implies `Reusable(approval_id) = false`, even when the caller did not receive a successful return value.

The test suite deliberately exposes the intermediate in-process projection mismatch after the post-commit fault. It verifies non-reuse, not automatic convergence of the stale in-memory projection.

## Safety boundaries

- A missing receipt is used to permit a retry only after a successful integrity-checked authoritative lookup.
- A committed receipt remains terminal across registry restart.
- These tests do not simulate power-loss hardware, filesystem cache behavior, SQLite corruption, malicious storage operators, or distributed network partitions.
- They do not establish TECT transition completion, evidence promotion, or scientific correctness.

## Next unresolved gap

Add an explicit ApprovalRegistry recovery operation that rebuilds or quarantines its in-memory status from the verified durable receipt and signed audit history. It must not fabricate a missing audit event or infer transition completion from consumption alone.


## Exact-head CI repair record — 2026-12-29

**Work item:** PR #1056.  
**Observed failing head:** `03e58d1629043be8b2291c24c8328121d218387f`.  
**Disposition:** TEST-ISOLATION REPAIR IMPLEMENTED; hosted verification pending.

- **Observed failure:** `test_fault_before_durable_commit_leaves_approval_retryable` failed in both the Universal Eventuality Registry `registry-contract` job and the M51 `finite-bridge` full-suite job. The focused registry test reported 151 passed and 1 failed; the M51 suite reported 2,471 passed, 1 failed, and 40 skipped.
- **Root cause:** the test monkeypatched `guard.consume` to inject a pre-commit interruption, then passed that same Python guard instance into the simulated restarted registry. The injected exception therefore remained active after the purported restart. The implementation's retry path was not reached.
- **Failed hypothesis:** treating reuse of the same guard object as a new-process restart. A new ApprovalRegistry alone does not reset monkeypatched state held by a reused guard object.
- **Correction:** retain the SQLite database path, construct a fresh `DurableApprovalConsumptionGuard` for the restarted registry, and independently verify the absent receipt before retrying. This models a new process-local adapter over the same durable store and preserves the original fault injection.
- **Evidence boundary:** the correction changes the test fixture only. It does not change SQLite transaction semantics, claim power-loss guarantees, or prove distributed consistency. The pre-commit case permits retry only after a successful integrity-checked lookup.
- **Residual gap:** after a post-commit interruption, the still-running original registry can retain a stale `ISSUED` projection while durable storage denies reuse. An explicit projection reconciliation/quarantine operation remains future work; this PR does not claim to solve it or fabricate a missing signed audit event.
- **Required verification:** rerun both previously failing workflows on the updated exact PR head; inspect job logs. Full repository tests, exact-head workflow status, independent clean-checkout reproduction, and formal proof remain pending until observed.


## Final exact-head verification — PR #1056

- Merged PR: https://github.com/tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture/pull/1056
- Final PR head: `a66f0ae286fbed09d19937dcab4f100a1b9b99cc`.
- All **13** pull-request workflow runs returned for that exact head completed successfully, including Universal Eventuality Registry, M51 equivalence checks, M51 ResearchOS assurance, Lean identity obligation, and real Lean replay integration.
- Earlier failures at the pre-repair head `03e58d1629043be8b2291c24c8328121d218387f` were inspected. Both failing jobs exercised the stale test that reused the monkeypatched guard instance. The corrected final head uses a fresh guard adapter over the same SQLite database and passed the exact-head workflow set.
- This verifies the committed regression tests and hosted workflows at the recorded head; it does not establish hardware power-loss guarantees, distributed consensus, automatic projection convergence, or scientific correctness.

## Module 14.13 — Read-only durable approval projection reconciliation

The next module adds a read-only classifier for the post-commit/pre-audit crash window. It validates the signed approval and the complete recovery snapshot, performs an integrity-checked durable receipt lookup, and distinguishes a matching receipt/audit pair from durable-consumption-ahead, missing receipt, digest conflict, invalid signature, and invalid audit history. It never mutates either store or fabricates the missing historical consumption event.
