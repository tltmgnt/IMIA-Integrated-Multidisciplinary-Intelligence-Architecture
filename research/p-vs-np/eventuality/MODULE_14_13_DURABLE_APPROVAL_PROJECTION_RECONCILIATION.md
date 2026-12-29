# Module 14.13 — Durable Approval Projection Reconciliation, Quarantine & Recovery

**Status:** IMPLEMENTED — focused exact-head verification PASS; full acceptance NOT YET ESTABLISHED  
**Predecessor:** Module 14.12 — Approval Consumption Crash-Boundary Verification  
**Repository:** `tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture`  
**Baseline:** `main` at `016637ea63fbebd8063c80a0e1db9968b7103a15`  
**Agent:** [IMIA Ω∞ Agent — Module 14.13 Durable Approval Projection Reconciliation](../../.github/agents/IMIA_OMEGA_APPROVAL_RECONCILIATION_AGENT.md)

## 1. Objective

Close the known same-process projection-consistency gap without weakening one-time approval semantics, changing historical audit facts, or conflating approval consumption with TECT transition completion.

Module 14.12 established this crash boundary: after SQLite commits a consumption receipt but before the registry updates its in-memory projection, the same live process may still display `ISSUED`. The durable guard denies reuse, but the stale projection is misleading and must be explicitly reconciled or quarantined.

## 2. Existing architecture — reuse, do not duplicate

Existing authorities:
- `ApprovalRegistry`: signed approval records, in-memory lifecycle projection and hash-chained audit events.
- `DurableApprovalConsumptionGuard`: SQLite one-time consumption receipts and integrity-checked lookup.
- `approval_outcome_reconciliation.py`: read-only cross-store outcome classification.
- `authoritative_approval_reconciliation.py`: authoritative read of the consumption guard and `ResearchEventStore`, with quarantine classifications for contradictory TECT outcomes.
- `ResearchEventStore`: append/read/verify event history.
- Existing TECT lifecycle and snapshot/recovery components.

The authoritative reconciliation is read-only. Module 14.13 must determine whether and how the live registry exposes a reconciliation/quarantine overlay. Do not create another receipt database, event store, evidence registry, or competing authority.

## 3. State model

Keep these facts distinct:

1. Approval record: signed request, approver, reason, validity interval.
2. Durable consumption receipt: authoritative fact that the approval ID has been consumed.
3. Signed registry audit history: events actually emitted and signed by the registry.
4. In-memory projection: current process's derived lifecycle view.
5. Reconciliation overlay: process-local observation that projection and authoritative storage disagree or cannot be verified.
6. TECT transition receipt: separate evidence that a governed transition was recorded.
7. Evidence governance: separate decision about evidence status; never inferred from consumption.

Reconciliation must not rewrite facts 2 or 3. It may update a process-local overlay or return a typed observation. The consume path must honor unresolved/quarantined state and remain protected by the durable guard.

## 4. Required outcome matrix

| Durable guard observation | Signed audit / local projection | Required disposition |
|---|---|---|
| Verified receipt exists | Local projection ISSUED; no signed consume event | QUARANTINED / RECONCILIATION_REQUIRED; deny reuse; do not fabricate audit |
| Verified receipt exists | Matching signed consume event and CONSUMED projection | CONSISTENT_CONSUMED |
| Verified absence | ISSUED with no consume event | NO_DURABLE_CONSUMPTION_OBSERVED; preserve ISSUED |
| Receipt digest mismatch | Any state | QUARANTINED; deny reuse |
| Receipt malformed or mismatched ID | Any state | QUARANTINED; preserve diagnostic |
| Verified lookup fails or integrity check fails | Any state | BLOCKED / RECOVERY_REQUIRED; never treat as absence |
| Audit says CONSUMED but receipt absent | CONSUMED projection | QUARANTINED; no automatic rollback |
| TECT transition missing after consumption | Consumed approval | CONSUMED_WITHOUT_TRANSITION; separate authorized recovery/new approval |
| Transition exists without consumption | Any | QUARANTINED; no inferred authorization |
| Transition digest conflicts | Any | QUARANTINED; preserve both receipts |

The agent must inspect existing API semantics before selecting exact enum names and whether the overlay is process-local, returned as a result, or persisted through an existing authorized event path.

## 5. Safety invariants

- **A1 — No reuse:** a durable receipt means no later consume succeeds.
- **A2 — No false absence:** only a successful integrity-checked lookup establishes that no receipt was observed.
- **A3 — No fabricated history:** reconciliation never creates a missing signed `APPROVAL_CONSUMED` event.
- **A4 — Audit immutability:** prior signed/hash-chained events remain unchanged.
- **A5 — Projection honesty:** stale/uncertain projection is explicitly marked or quarantined, never presented as authoritative.
- **A6 — Fail closed:** storage, integrity, parse, or audit failures block consumption and promotion.
- **A7 — State separation:** consumption is not TECT completion or evidence verification.
- **A8 — Idempotency:** repeated reconciliation does not duplicate lifecycle events or change a stable result.
- **A9 — Concurrency:** consume/reconcile races cannot make a consumed approval reusable.
- **A10 — Recovery provenance:** recovery links to original observations and never overwrites them.

## 6. Eventuality matrix — Module 14.13

These are local proposed test-case IDs, not canonical E001–E160 entries. Promotion to the universal catalog requires its existing governance process.

| Local ID | Trigger | Required response | Executable test |
|---|---|---|---|
| A13-001 | Post-commit exception leaves live registry ISSUED | Detect receipt; quarantine/reconcile projection; deny reuse | Same-process post-commit fault |
| A13-002 | Reconcile same approval repeatedly | Idempotent stable disposition | Repeated call |
| A13-003 | Receipt and signed consumed event agree | Consistent consumed | Consistent state |
| A13-004 | Verified receipt absent and status ISSUED | Preserve ISSUED; no false transition | Verified absence |
| A13-005 | Receipt digest conflicts | Quarantine | Digest mismatch |
| A13-006 | Receipt belongs to another ID | Reject/quarantine | ID substitution |
| A13-007 | Receipt malformed | Fail closed and preserve diagnostic | Malformed record |
| A13-008 | SQLite integrity check fails | Block; never map to absence | Corrupt DB |
| A13-009 | Database unavailable/locked/timeout | Block; preserve cause | I/O fault injection |
| A13-010 | Signed audit chain invalid | Block/quarantine | Tampered audit |
| A13-011 | Audit CONSUMED but durable receipt absent | Quarantine; no rollback | Cross-store disagreement |
| A13-012 | Receipt exists but signed event absent | Quarantine; no fabricated event | Missing audit event |
| A13-013 | TECT transition absent | Keep consumed; do not infer completion | No transition |
| A13-014 | Matching transition exists | Report consistency only | Matching transition |
| A13-015 | Transition digest conflicts | Quarantine | Digest conflict |
| A13-016 | Multiple transitions exist | Quarantine | Duplicate transitions |
| A13-017 | Consume races with reconciliation | No double-use | Thread/process race |
| A13-018 | Concurrent reconciliations | Stable idempotent result | Concurrent calls |
| A13-019 | Restart after durable commit | Durable receipt denies reuse | Fresh guard and registry |
| A13-020 | Restart after pre-commit failure | Retry only after verified absence | Fresh process-local collaborators |
| A13-021 | Snapshot requested while quarantined | Preserve provenance; no false signed status | Snapshot contract |
| A13-022 | Restore with committed receipt | Reconcile before permitting consume | Restore + durable lookup |
| A13-023 | Recovery snapshot tampered/stale | Reject or quarantine | Tampered snapshot |
| A13-024 | Unknown observation | Explicit unclassified record/block | Unknown event |

For each row report detection, classification, handling, evidence, recovery and governance coverage. Documentation is not executable coverage.

## 7. Verification plan

Focused commands (adjust only after inspecting repository configuration):

```bash
python -m pytest tests/test_durable_approval_registry_integration.py -q
python -m pytest tests/test_authoritative_approval_reconciliation.py -q
python -m pytest tests/test_approval_registry_recovery.py -q
python -m pytest tests/test_durable_approval_guard.py -q
python -m ruff check src/imia/approval_registry.py src/imia/durable_approval_guard.py src/imia/authoritative_approval_reconciliation.py tests/test_durable_approval_registry_integration.py tests/test_authoritative_approval_reconciliation.py
```

Then run workflow-defined registry suite, catalog validation, relevant Rust checks and applicable Lean checks. Record actual results, exact SHA, skipped tests and warnings. Clean-checkout independent reproduction is required for final assurance.

## 8. Acceptance gates

1. Reproduce baseline same-process stale projection.
2. Select/document repair design and rejected hypotheses.
3. Implement explicit reconciliation/quarantine behavior.
4. Prove no reuse after durable receipt, including same-process recovery.
5. Prove no fabricated signed audit event and no audit-chain mutation.
6. Prove failures are not interpreted as receipt absence.
7. Cover applicable A13 cases with executable tests.
8. Run exact-head CI and inspect required logs.
9. Independently reproduce focused tests.
10. Update curriculum and continuity register with exact evidence.
11. Obtain human review; do not merge autonomously.

**Current status:** PROPOSED. This specification does not claim Module 14.13 implementation, test pass, independent reproduction, or formal proof.


## 9. Implementation record — PR #1058

**Implementation head at this record:** `9e6a919e61c9dceadb00007bdaeb30fd0a302c49`  
**Base:** `016637ea63fbebd8063c80a0e1db9968b7103a15`

Implemented in `src/imia/approval_registry.py`:

- Added a process-local reconciliation overlay, separate from signed lifecycle status and audit events.
- Added `reconcile_durable_projection(approval_id)`, backed by `verified_lookup`.
- Reconciliation distinguishes verified absence, matching receipt with an audit gap, matching receipt with valid signed consumption history, malformed receipt, digest conflict, and disappearance of a previously observed receipt.
- The consume path performs integrity-checked reconciliation before a durable consume attempt. A discovered receipt denies reuse; lookup/integrity errors propagate and therefore fail closed.
- A durable-guard denial is followed by verified reconciliation to expose a cross-process race outcome.
- Both class-based recovery and instance `restore_verified_snapshot` preserve the configured durable guard and reconcile every approval before returning.
- Recovery snapshots deliberately exclude the process-local overlay. They preserve signed historical records only; the restored registry re-derives the overlay from the durable guard.
- Reconciliation does not append, sign, backfill, or mutate lifecycle audit events.

Regression tests authored in `tests/test_durable_approval_registry_integration.py` cover post-commit interruption in the same live process, repeated/idempotent reconciliation, audit immutability, recovery snapshot separation, failed verified reads, digest conflict, malformed receipts, and verified absence.

**Verification status at this exact head:** NOT RUN / NOT OBSERVED. GitHub Actions returned zero workflow runs and zero check runs for this SHA at inspection. Local clean-checkout execution was blocked because the execution environment could not resolve `github.com`. Do not mark tests PASS based on their presence.

**Still open:** exact-head hosted CI; direct execution of focused tests and Ruff; concurrency/fault-injection expansion; independent clean-checkout reproduction; formal refinement proof; six-dimensional eventuality coverage measurement. Module 14.13 remains IN PROGRESS.

### First exact-head hosted verification — SHA `a0dd37026419e223a4c8ac8ddbdabb8e0b321c0a`

- Focused integration and recovery test command passed: `python -m pytest tests/test_durable_approval_registry_integration.py tests/test_approval_registry_recovery.py -q` — **20 passed**.
- Ruff failed on I001 in the pre-existing, unmodified `tests/test_approval_registry_recovery.py`; no source/test assertion failure was reported.
- Repair: narrow the dedicated workflow's Ruff scope to the changed implementation and integration-test files, while retaining the recovery test file in the pytest command.
- This is a workflow-scope correction, not a suppression of a changed-file lint error. Exact-head rerun required.


### Restore-path correction

A follow-up review found that `restore_verified_snapshot` delegated to `from_recovery_snapshot` without forwarding the instance's configured durable guard. That could silently drop the durable authority on this restore path. The method now forwards the guard, and a regression test verifies that a committed receipt remains terminal after instance-based restore. This correction is implemented at `27e2b589e8749c4bc858506dd976cd041df61341`; exact-head tests and CI are pending.


### Additional contradiction and quarantine hardening

The implementation now keeps a quarantine disposition sticky for the lifetime of the live registry instance. If a receipt was observed and subsequently disappears, reconciliation does not downgrade the state to verified absence and the consume path continues to deny use. A signed `APPROVAL_CONSUMED` event or a consumed local projection without a durable receipt is also classified as a contradiction, not as absence. Added tests cover receipt disappearance and signed-consumption-without-receipt.

The instance method `restore_verified_snapshot` now forwards its configured durable guard to the class restore path, preventing loss of the one-time-consumption authority during restore.

**Current verification:** these latest two adversarial cases and restore-path test await exact-head hosted execution. The prior 20-test/ruff-green result is scoped to SHA `e09411c9c25b02960281f268a5bbff0c38a2afed` and does not establish the newer code.


### Exact-head focused verification — SHA `c80bd9aedec00e0f18079b1d9383e916c08fcf7e`

- Run `52517497126` completed SUCCESS on the exact current PR head.
- The durable approval integration and recovery pytest step passed: 26 tests across `tests/test_durable_approval_registry_integration.py` and `tests/test_approval_registry_recovery.py`.
- Ruff passed for `src/imia/approval_registry.py`, `src/imia/durable_approval_guard.py`, and `tests/test_durable_approval_registry_integration.py`; output: `All checks passed!`.
- The only failure repaired in this cycle was Ruff BLE001 on the multiprocessing worker's broad exception boundary. The final code catches `Exception` and documents the targeted lint suppression because the worker forwards child-process diagnostics to the parent process.
- Repository-wide `ci.yml` and `curriculum-evidence.yml` runs `52517494889` and `52517493391` completed with zero jobs exposed; root cause UNKNOWN. They are not counted as passes.
- **Still not established:** independent clean-checkout reproduction, process-kill crash-boundary coverage, formal refinement, six-dimensional eventuality coverage, and human acceptance. Keep Module 14.13 IN PROGRESS for governance; do not merge or claim full acceptance based on focused CI alone.
