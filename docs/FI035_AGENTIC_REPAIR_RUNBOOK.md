# FI-035 PR #1174 — Agentic Repair and Assurance Runbook

## Purpose and authority

This runbook configures the existing Rust-first IMIA engineering agent for PR #1174. It does not create a second event registry, reproduction authority, or merge authority. It reuses:

- `tools/imia-engineering-agent` for repository audit, canonical event-catalog audit, task journaling, commit-bound evidence metadata, TECT-X transitions, and the optional reasoning adapter.
- `research/p-vs-np/eventuality/UNIVERSAL_EVENTUALITY_REGISTRY.json` as the canonical eventuality inventory.
- `CampaignEvidenceRegistry` for authoritative independent-reproduction records.
- Existing FI-034/FI-035 implementation, regression suites, and GitHub Actions workflows.

The agent may inspect, diagnose, propose, implement narrowly scoped changes on the authorized PR branch, and run allowlisted checks. It must not merge, approve, close, force-push, alter branch protection, publish releases, or claim formal correctness. Human authorization remains mandatory for consequential GitHub actions.

## Pinned starting observation

- Repository: `tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture`
- PR: #1174
- Branch: `feat/fi035-serialize-local-state-anchor-acceptance`
- Base: `main`
- Base SHA observed: `c6ab8ceb2f63f02f8c52fe878b6b8d60e21c6d90`
- Repair head observed when this runbook was authored: `ad3fb7d372b868aa469384ffaa87728e900b57ff`
- PR state at observation: open, draft, not merged.
- The preceding focused workflow run #12 passed 25 regression tests but failed Ruff with I001. A third import-order correction was committed at the pinned head above.
- No exact-head workflow run had appeared for that third correction at the time of observation.

This is a starting observation, not a permanent pin. At every stage, query GitHub again. If the PR head changes, invalidate all prior exact-head evidence for the changed revision, record the old and new SHAs, and restart the applicable verification gates. Never use a green result from another SHA.

## Agent roles and separation of duties

| Role | Responsibility | Forbidden authority |
|---|---|---|
| Coordinator | Owns task scope, stage, budget, and stop conditions | Cannot self-approve or merge |
| Repository analyst | Reads PR diff, source, tests, workflows, dependencies, and history | Cannot infer passing checks |
| Eventuality analyst | Maps applicable canonical events and six coverage dimensions | Cannot mark documentation as test coverage |
| Failure analyst | Retrieves exact workflow/job logs and reproduces root causes | Cannot suppress failed evidence |
| Repair planner | Compares hypotheses and selects the smallest justified change | Cannot edit before baseline and plan |
| Implementation worker | Makes scoped changes on the existing PR branch | Cannot broaden scope or rewrite history |
| Test engineer | Adds deterministic regression, adversarial, and recovery tests | Cannot weaken existing assertions |
| Independent verifier | Reproduces from a separate clean checkout/process where feasible | Must disclose shared tools and assumptions |
| Evidence curator | Records SHA, commands, run/job IDs, logs, artifacts, and limitations | Cannot promote an unverified result |
| Curriculum curator | Records failure, rejected hypotheses, repair, and reusable lessons | Cannot mark module complete prematurely |
| TECT-X governor | Enforces evidence gates and disposition | Cannot authorize human-only GitHub actions |

These are logical roles. Multiple roles may be performed by one model, but that is not independent verification. If an external reasoner is configured, treat its output as an untrusted proposal, not as a verifier or approval authority.

## State machine

```text
REQUESTED
  -> SCOPE_LOCKED
  -> REPOSITORY_INSPECTED
  -> BASELINE_CAPTURED
  -> FAILURE_REPRODUCED
  -> EVENTUALITIES_MAPPED
  -> ROOT_CAUSE_ACCEPTED
  -> REPAIR_PLAN_REVIEWED
  -> IMPLEMENTED
  -> TARGETED_TESTED
  -> FULL_CI_VERIFIED
  -> ADVERSARIALLY_TESTED
  -> INDEPENDENTLY_REPRODUCED
  -> GOVERNED
  -> CLOSED

Any stage may transition to:
BLOCKED | INCONCLUSIVE | QUARANTINED | RECOVERY_REQUIRED
```

No state may be skipped because a model predicts success. Failure and inconclusive states are retained in the journal.

## Mandatory execution procedure

### Phase 0 — Scope lock

1. Confirm PR #1174 is open and identify current base/head SHA.
2. Confirm branch name and changed-file list.
3. Confirm allowed scope: FI-035 serialization, its regression tests, relevant recovery tests, focused workflow, and directly necessary documentation.
4. Preserve the no-merge/no-close/no-approval boundary.
5. Stop if the branch, head, PR state, or working-tree ownership is ambiguous.

### Phase 1 — Baseline and exact failure

1. Fetch the complete PR patch and all changed filenames.
2. Fetch current source for `approval_policy_anchor.py`, `approval_policy_state.py`, the FI-035 test, and every relevant FI-034/FI-033/FI-032 test.
3. Fetch the FI-035 workflow definition.
4. Enumerate every PR-event workflow run for the current head; inspect jobs and logs, not only summary badges.
5. Classify every check as PASS, FAIL, PENDING, SKIPPED, CANCELLED, STALE, or NOT_APPLICABLE with evidence.
6. Preserve the earlier failure: run #12 had 25 passing tests and Ruff I001. The actual Ruff import ordering was `threading` in the standard-library group, blank line, then `pytest` in the third-party group.
7. Do not assume the third correction fixed lint until a workflow run for the current SHA proves it.

### Phase 2 — TGA-Ω for FI-035

Model the relevant system as:

`S_t = (local SQLite head, external monotonic anchor, CAS adapter, transaction boundary, retry/recovery path, tests, CI evidence, governance)`

Target state requires serialized local writers across validation, external CAS, and local commit; exact-snapshot retry after interruption; deterministic concurrency tests; exact-head verification; and explicit same-host scope.

Assess five gap classes:

- Structural: transaction ownership, connection lifecycle, adapter contract, test hooks.
- Connectivity: local transaction to external CAS and recovery behavior.
- Evidence: exact commit, workflow/job identity, retained logs and artifacts.
- Transition/recovery: rollback, retry, contention, commit failure, stale predecessor.
- Verification/governance: deterministic test oracle, independent reproduction, scope-limited claims, human-only merge.

Do not invent numerical weights. Prioritize concrete safety failures: unsafe anchor advancement, stale local state, non-deterministic race tests, lost transaction rollback, stale evidence, and unsupported cross-host claims.

### Phase 3 — Applicable eventuality inventory

Use the canonical registry; do not create a parallel universal catalog. For this PR, map at least:

| Event family | Required scenario |
|---|---|
| Input and identity | Invalid signature, wrong root fingerprint, wrong expected predecessor |
| State integrity | Missing, stale, divergent, restored, or corrupted local head |
| Anchor integrity | Wrong pin, stale anchor, CAS conflict, adapter error |
| Concurrency | Two writers, competing successors, same successor duplicate, lock timeout |
| Transaction | BEGIN failure, read failure, local write failure, commit failure, rollback |
| Crash/recovery | Crash before CAS, after CAS before local commit, exact retry, non-exact retry |
| Persistence | SQLite busy/locked, I/O error, malformed DB, disk full |
| Evidence | Missing log, stale run, wrong SHA, cancelled/skipped check |
| CI | Dependency install failure, pytest failure, Ruff failure, workflow not triggered |
| Adversarial | Malicious adapter, contradictory anchor response, exception injection |
| Scope | Cross-host writers, privileged anchor rollback, malicious storage adapter |
| Governance | Attempted merge with pending checks, unsupported assurance promotion |

Each mapped event must identify trigger, preconditions, expected behavior, response, state transition, evidence, recovery, terminal disposition, test, and governance owner. Mark unknown scenarios UNCLASSIFIED and investigate; never count them as PASS.

### Phase 4 — Root cause and repair hypothesis review

For every failure:
1. Capture exact command, run ID, job ID, commit SHA, exit status, and relevant log lines.
2. Separate symptom from cause.
3. Compare at least two plausible hypotheses for nontrivial failures.
4. Reject hypotheses inconsistent with logs or source.
5. Select the smallest change that restores the acceptance condition.
6. Record rollback strategy and affected downstream tests.
7. Require human review before any security-sensitive broadening.

For the known I001 failure, verify the exact import ordering using the repository's Ruff configuration and the actual CI command. Do not make another speculative reorder.

### Phase 5 — Implementation and regression

The implementation worker must:
- Preserve the existing SQLite transaction contract and public API compatibility.
- Keep exception handling narrow where expected failures are typed; unexpected failures must remain visible and fail closed.
- Never permit external anchor advancement when the local transaction cannot safely commit.
- Preserve crash-retry semantics and negative evidence.
- Avoid introducing new frameworks, event registries, or alternate reproduction stores.

The concurrency regression must establish a real happens-before relation:
1. First writer begins the local write transaction.
2. First writer pauses inside external CAS while retaining the SQLite reservation.
3. Second writer signals immediately before attempting its own write reservation.
4. Test observes that the second writer has not entered the protected acceptance body while the first transaction is held.
5. Release first writer; verify first local commit completes.
6. Verify second writer resumes, re-reads state, and rejects the competing successor.
7. Verify external anchor remains exactly at the first accepted snapshot.
8. Assert both threads terminate; all waits have bounded timeouts; thread exceptions are surfaced to the main test.

A signal emitted before calling the acceptance function is insufficient evidence that the second writer reached the SQLite lock boundary. If the test cannot observe that boundary without production-code distortion, use a test-only connection factory/proxy or another deterministic synchronization seam and document its limitations. Avoid sleep-only race assertions.

### Phase 6 — Verification

Run, in order:
1. Focused FI-035 test.
2. FI-034 local-state preflight tests.
3. FI-033 process-crash recovery tests.
4. FI-032 exact-retry recovery tests.
5. Other workflow-listed anchor contention and recovery regressions.
6. Ruff using the exact workflow command.
7. Relevant full Python tests and repository-prescribed checks.
8. Any independent process/clean-checkout reproduction that is feasible.

For every result record exact SHA, command, toolchain, exit code, run/job ID, and artifact/log reference. A queued, skipped, cancelled, stale, or unavailable check is not PASS. A passing pytest suite is not a formal proof.

### Phase 7 — Independent and adversarial verification

At minimum challenge:
- CAS conflict and contradictory adapter responses.
- SQLite busy/locked and transaction-start failure.
- Local commit failure after external CAS.
- Process interruption around the external-CAS/local-commit boundary.
- Duplicate retry and competing successor.
- Malformed/stale local database state.
- Stale CI result or result from a different SHA.
- Missing or incomplete evidence.
- Unexpected exception in either worker thread.

Retain both sides of any disagreement, quarantine affected evidence, minimize the counterexample, and add a regression fixture. A second run by the same process is repeatability, not independent reproduction.

### Phase 8 — TECT-X acceptance

Use these dispositions:

- REJECT: repair does not satisfy the specified safety property.
- REVALIDATE: code changed or required evidence is stale/incomplete.
- ESCALATE: conflict, ambiguous authority, or security boundary requires human decision.
- BLOCK: critical acceptance evidence missing or failed.
- ACCEPT: all required engineering gates pass with current exact-head evidence and authorized human governance.

Minimum required gates:
- Current PR identity and exact head confirmed.
- Ruff passes on exact head.
- Focused and required regression tests pass on exact head.
- Deterministic concurrency boundary is tested.
- Recovery and fault-injection cases pass.
- No required workflow is pending, skipped, cancelled, or stale.
- Independent reproduction is either completed or explicitly marked NOT_ESTABLISHED with the resulting scope restriction.
- No claim of cross-host consensus, privileged rollback resistance, or formal proof without separate evidence.
- Human approval for merge is explicit and separate from agent acceptance.

The PR must remain open and unmerged until the user explicitly authorizes a merge after acceptance gates are satisfied.

### Phase 9 — Curriculum and continuity

Append a cumulative record containing:
- PR #1174, repository, branch, base SHA, every tested head SHA.
- Original I001 failure and exact run/job.
- Failed import-order hypotheses and why they failed.
- Final correction and its exact commit.
- Deterministic concurrency-test improvement.
- Commands, toolchains, workflow run/job IDs, artifacts, and outcomes.
- Adversarial and recovery scenarios.
- Independent reproduction state.
- Formal proof state (currently NOT_ESTABLISHED).
- Residual risks and next TGA-Ω gaps.
- Reusable lesson: never infer Ruff import ordering; follow the configured linter's actual diagnostic and verify on the exact resulting commit.

Do not mark the module complete until evidence supports it.

## Controller integration

From repository root:

```bash
cargo run --manifest-path tools/imia-engineering-agent/Cargo.toml -- catalog-audit .
cargo run --manifest-path tools/imia-engineering-agent/Cargo.toml -- audit .
cargo run --manifest-path tools/imia-engineering-agent/Cargo.toml -- init-task . fi035-pr1174 "Repair and verify FI-035 PR #1174"
cargo run --manifest-path tools/imia-engineering-agent/Cargo.toml -- status . fi035-pr1174
```

For each stage, append evidence with the exact current HEAD and a retained reference:

```bash
cargo run --manifest-path tools/imia-engineering-agent/Cargo.toml -- record-evidence . fi035-pr1174 <evidence-id> verification <EXACT_40_CHAR_SHA> <RUN_JOB_OR_ARTIFACT_REFERENCE> <PASS|FAIL|INCONCLUSIVE|BLOCKED>
```

Use evidence kinds supported by the controller, including `verification`, `adversarial`, `recovery`, `independent_reproduction`, and `human_approval`. Do not fabricate a PASS reference. Re-run `status` after each append and request only transitions allowed by the controller's TECT-X gate. The controller's evidence references are metadata pointers; reviewers must inspect the actual artifacts and logs.

If `IMIA_REASONER_COMMAND` is configured, use the existing `reason` adapter only to propose hypotheses and plans. Do not give it credentials or permission to merge. Its output is not evidence.

## Coverage accounting

Report each dimension separately with explicit numerator, denominator, exclusions, and references:

- detection
- classification
- handling
- evidence persistence
- recovery
- governance

Use event states `NOT_IMPLEMENTED`, `NOT_TESTED`, `PASS`, `FAIL`, `BLOCKED`, or justified `NOT_APPLICABLE`. Documentation-only entries do not count as executable coverage. Unknown events do not count as PASS. If any critical event lacks an executable test or required evidence, acceptance is BLOCKED.

## Stop conditions

Stop and preserve the journal if:
- PR head changes unexpectedly during implementation or verification.
- A required workflow is absent, stale, skipped, cancelled, or still pending.
- The test cannot establish the required concurrency ordering.
- A local-state or external-anchor failure could permit unsafe advancement.
- An unexpected exception is hidden or swallowed.
- Evidence provenance cannot be inspected.
- The proposed fix expands into cross-host consensus or privileged rollback protection without a separately reviewed design.
- Human authorization is needed for a consequential action.

## Current disposition at runbook creation

`REVALIDATE`: the third import-order correction is committed at the pinned starting observation, but no exact-head CI pass was available at authoring time. Deterministic lock-boundary synchronization remains an open test-quality obligation. The PR is not accepted, not independently reproduced, not formally proved, and must not be merged on this evidence.
