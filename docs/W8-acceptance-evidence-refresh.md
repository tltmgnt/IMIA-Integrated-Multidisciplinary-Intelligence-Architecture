# W8 acceptance evidence refresh — after W8.38

**Baseline:** main after PR #682 merge commit `8f4e885e40eb82fee4ad183f3193fddfb7e479aa`.  
**Governing acceptance issue:** [#496 — reconstruct and safely resume durable autonomous research sessions](https://github.com/tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture/issues/496).

This addendum supersedes the stale W8.37/W8.38 status statements in the earlier acceptance audit. It records repository evidence; it does not claim that production disaster-recovery operations have been performed.

## W8.37 — integrated OS-process recovery

**Disposition: IMPLEMENTED in merged code; exact CI evidence recorded.**

The test `tests/test_w8_37_integrated_process_recovery.py` runs three independent Python interpreter phases:

1. **Create:** builds a nontrivial session with processed and queued questions, retained result, budget values, scheduler task/reservation, learning forecast, consumed approval, and content-addressed artifact; checkpoints the recovery bundle and writes a canonical expected snapshot.
2. **Resume:** a fresh process restores the session and all components, compares persisted values, verifies artifact reconciliation, and confirms restore does not dispatch adapters or replay external effects. A denied policy branch proves no task mutation and no approval callback; the allowed branch requires fresh policy/approval validation and records authorization without dispatching an adapter.
3. **Verify:** a third process restores again and verifies session continuity, task attempt/reservation/recovery state, learning ledger, consumed approval, artifact manifest, event chain, and audit validity.

This is substantially stronger than reading persisted rows: the process objects are not shared across phases. Deterministic host callbacks remain test doubles and do not prove production approver identity, remote-effect truth, or exactly-once external execution.

Supporting merged work includes PRs #677 and #680; PR #681 adds the crash/operational recovery matrix and runbook.

## W8.38 — crash and operational recovery

**Disposition: IMPLEMENTED regression coverage for the documented SQLite/artifact boundaries; operational restore drill remains an external acceptance activity.**

Merged test coverage now includes:

| Boundary | Evidence | Expected invariant |
|---|---|---|
| Event-row insertion | `test_w8_38_recovery_failure_matrix.py` | Event row and session head do not partially commit; retry succeeds |
| Event-head update | `test_w8_38_recovery_failure_matrix.py` | Event row and head roll back together; retry succeeds |
| Scheduler component checkpoint write | `test_w8_38_component_migration_crash_boundaries.py` | Session/scheduler checkpoint bundle, event head, and event count remain unchanged; retry succeeds |
| Session component checkpoint write | `test_w8_38_session_checkpoint_crash_boundary.py` | Session/scheduler checkpoint bundle, event head, and event count remain unchanged; retry succeeds |
| Migration component-binding write | `test_w8_38_component_migration_crash_boundaries.py` | Migration event, schema, checkpoint rows, and component bindings roll back; retry migrates once |
| Artifact published before checkpoint reference | `test_w8_38_recovery_failure_matrix.py` | Unreferenced object remains an orphan, not accepted session evidence |
| Missing referenced artifact | `test_w8_38_recovery_failure_matrix.py` | Verification fails closed |

The runbook in `docs/W8.38-crash-operational-recovery-matrix.md` covers quiescing, SQLite-consistent backup, full artifact-root backup, separate signing-key custody, restore verification, explicit schema migration, key rotation/revocation reconciliation, access controls, independent audit anchoring, and controlled post-restore resume.

The test suite uses deterministic SQLite fault injection. It does **not** simulate sudden power loss across every filesystem/storage controller, establish directory-entry durability on every platform, or make SQLite and artifact storage one distributed transaction.

## CI evidence

- PR #681: W8.38 recovery matrix and operator runbook merged after its exact-head checks passed.
- Follow-up commit `7596dfc222d031fbd0a86cc2c3403df0f9d102f3`: component-checkpoint and migration-boundary tests passed all 8 check runs and all 3 workflow runs. This commit was made directly on `main`, not through a reviewed PR.
- PR #682: session-checkpoint transaction failure regression merged at `8f4e885e40eb82fee4ad183f3193fddfb7e479aa`. Exact PR head `c6a545f78ba101d44344181f33113cdbdf869e20` passed **13/13 check runs and 8/8 workflow runs**.

These are software-test and assurance results on the cited commits. They are not a substitute for the operational restore drill or external trust controls.

## Remaining W8 acceptance work

1. Perform and retain an **isolated restore drill** using a SQLite-consistent backup plus the complete artifact root; verify integrity, event-chain continuity, checkpoint/component bindings, artifact digests, signing-key availability/revocation state, and inert restore.
2. Verify that the independent audit anchor is deployed outside the SQLite writer/backup-administrator trust domain, or explicitly record it as a deployment prerequisite if it is not yet deployed.
3. Review the original issue #496 requirements against named tests and runbooks, then run the required full Python suite, lint, dedicated recovery workflows, ResearchOS assurance, and applicable Lean/independent reference checks on one final exact PR head.
4. Obtain the authorized human acceptance review required by issue #496.

**Do not close issue #496 yet.** The code-level W8.37/W8.38 evidence is now materially complete, but the operational restore drill, external trust controls, and final acceptance review are not evidenced by repository CI alone.

## Next execution gate

Run the isolated restore drill and record its reproducible procedure, environment, backup identifiers/digests, restore verification results, event/checkpoint/artifact comparisons, key-state reconciliation, and any deviations. If the drill cannot be performed in this environment, keep it explicitly as an operator-owned release gate rather than fabricating a result.
