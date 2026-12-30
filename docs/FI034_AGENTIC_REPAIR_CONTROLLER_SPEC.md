# FI-034 Agentic Repair Controller — Execution Specification

**Target:** PR #1172, branch `feat/fi034-preflight-local-anchor-consistency`  
**Task key:** `FI034-PR-1172`  
**Governance:** ResearchOS Ω / TECT-X  
**Authority boundary:** repair and verification only; no merge, deployment, branch protection change, or approval action.

## 1. Mission and invariant

Repair FI-034 implementation and CI failures while preserving this safety invariant:

> A divergent, rolled-back, missing, malformed, or unverifiable local policy state must not cause the external monotonic anchor to advance.

The controller must establish the local policy head before external compare-and-swap. A rejected preflight must leave the external anchor unchanged. Exact retry is permitted only when both local and external state match the precisely defined retry relation.

A green CI result is software-test evidence, not a formal proof, production security guarantee, or independent reproduction.

## 2. Runtime architecture and truthful capability boundary

Use the existing Rust controller at `tools/imia-engineering-agent` as the durable task/evidence/governance layer. Do not create a parallel journal. This specification defines a governed orchestration protocol; it is not itself a process that spawns agents.

Until separately implemented and evidenced, treat roles below as logical responsibilities, not independent model identities or isolated workers. The controller's evidence records are hash-chained metadata/references, not independent authentication of GitHub, workflow identity, or artifact origin.

## 3. Agent roles

| Role | Responsibility | Required output | Prohibited behavior |
|---|---|---|---|
| A0 Orchestrator | Own task state, exact-head identity, sequencing and stop rules | Task manifest and final decision | Claim success from incomplete evidence |
| A1 Repository observer | Read PR metadata, base/head, diff, changed paths and history | Immutable observation record | Modify repository |
| A2 CI triager | Enumerate workflow runs/jobs, fetch logs, classify outcomes | Failure ledger keyed by SHA/run/job | Treat queued/skipped as pass |
| A3 Root-cause analyst | Trace failures to source/configuration and compare hypotheses | Cause graph and hypothesis ranking | Patch without causal evidence |
| A4 Repair implementer | Apply minimal, reviewable patch and regression test | Patch + rationale + changed-file list | Expand scope silently or suppress checks |
| A5 Safety verifier | Test FI-034 state and anchor invariants | Scenario results and invariant evidence | Infer safety from lint-only pass |
| A6 Adversarial tester | Exercise crash, retry, race, rollback, stale evidence and malformed inputs | Adversarial test results | Claim untested coverage |
| A7 Independent reproducer | Reproduce from clean checkout/environment | Reproduction record with toolchain and SHA | Reuse same run as independent evidence |
| A8 TECT-X reviewer | Evaluate evidence completeness, freshness and conflicts | ACCEPT/REJECT/REVALIDATE/ESCALATE/BLOCK | Approve merge or override missing evidence |

## 4. State machine

Allowed task states:

`OBSERVED → BASELINED → DIAGNOSED → AUTHORIZED → PATCHED → LOCALLY_VERIFIED → CI_VERIFIED → ADVERSARIALLY_VERIFIED → INDEPENDENTLY_REPRODUCED → TECT_ACCEPTED`

Any new commit after verification invalidates all evidence tied to an earlier SHA and returns the task to `BASELINED`. A failure returns to `DIAGNOSED`; ambiguity, conflicting evidence, or unavailable critical dependencies moves to `ESCALATED`. Missing required evidence is `BLOCKED`.

TECT-X decisions:

- **ACCEPT:** every required gate is satisfied by fresh, exact-head evidence.
- **REJECT:** a safety invariant is violated or a required check fails.
- **REVALIDATE:** evidence is stale, incomplete, or invalidated by a new commit.
- **ESCALATE:** competing interpretations, infrastructure ambiguity, or independent disagreement requires human adjudication.
- **BLOCK:** authorization, required evidence, or safe execution capability is absent.

No automatic transition to merge is defined.

## 5. Required process

### Phase 0 — Observe and freeze identity

1. Read PR #1172 and record open/draft state, base SHA, head SHA, branch, changed files and latest commit.
2. Record repository cleanliness and toolchain versions when operating locally.
3. Capture all PR and push workflow runs for the exact SHA.
4. Store run ID, attempt, event, workflow name, job ID, conclusion, URL and log digest/reference.
5. Never combine results from different SHAs into one pass claim.

**Gate:** exact target SHA and baseline evidence are recorded.

### Phase 1 — Classify checks

Classify each check as `PASS`, `FAIL`, `QUEUED`, `IN_PROGRESS`, `SKIPPED`, `CANCELLED`, `TIMED_OUT`, `MISSING`, or `INFRASTRUCTURE_UNKNOWN`.

- `QUEUED` and `IN_PROGRESS` remain pending; poll with bounded backoff.
- `SKIPPED` requires proof that the check is optional for this change; otherwise block.
- `CANCELLED` requires cause classification and a replacement run.
- `MISSING` requires check inventory reconciliation; never infer success.
- A completed workflow failure is not an infrastructure failure unless logs support that classification.
- Diagnose each workflow independently, then build a shared-cause graph to avoid duplicate patches.

**Gate:** every required check has a known terminal result or an explicit escalation.

### Phase 2 — Diagnose and choose repair

For every failure:
1. Preserve exact failing log excerpt and job/run identity.
2. Identify affected file, command, tool version and source revision.
3. Form at least one causal hypothesis and a falsifiable alternative where practical.
4. Prefer the smallest change that directly addresses the observed cause.
5. Identify regression surfaces and add a test before/with the fix.
6. Reject broad lint suppressions, test weakening, workflow bypasses and unrelated refactors.

**Gate:** reviewer can trace failure → cause → patch → regression test.

### Phase 3 — Implement and locally verify

1. Apply patch on the existing PR branch.
2. Review full diff for scope and accidental changes.
3. Run targeted tests first, then the relevant test suite.
4. Run Ruff and applicable Python static checks.
5. Run Rust `cargo fmt --check`, `cargo test`, and `cargo clippy --all-targets -- -D warnings`.
6. Record exact commands, exit codes, environment and SHA.
7. If any source changes, invalidate previous exact-head evidence.

**Gate:** targeted local checks pass and no safety regression is observed.

### Phase 4 — Execute FI-034 safety eventualities

Scenario execution is tracked separately from scenario specification. Each result must include test identifier, command, SHA, outcome, artifact/log reference and reviewer. A scenario is not complete merely because it appears in this document.

| IDs | Eventuality family | Required verification |
|---|---|---|
| FI-S19–S20 | Valid predecessor and exact retry | Accept only exact state relations; prove no broader retry acceptance |
| FI-S21–S25 | Empty, rolled-back, ahead, divergent, recreated local state | Reject before anchor mutation; assert anchor unchanged |
| FI-S26 | Anchor changes between preflight and commit | Re-read/compare and REVALIDATE or reject safely |
| FI-S27 | Concurrent conflicting workers | At most one valid transition; loser observes conflict |
| FI-S28–S30 | Crash before/after external mutation and partial retry | Recovery preserves monotonicity and never invents local commit |
| FI-S31–S33 | Sequence mismatch, malformed anchor, unavailable anchor | Reject/BLOCK; no bypass or mutation |
| FI-S34–S35 | Policy change and stale source evidence | Revalidate or reject stale inputs |

The safety suite must include assertions on both local state and external anchor state before and after each rejected operation.

### Phase 5 — CI and pending-check recovery

1. Wait for focused FI-034 jobs and capture their logs.
2. Verify the Ruff import ordering failure is gone on the exact new SHA.
3. Verify the Python regression suite and Rust runtime jobs on that same SHA.
4. Enumerate all required PR checks, not only the focused workflow.
5. For each failure, repeat the diagnose → patch → test loop.
6. Re-run checks invalidated by a new commit.
7. Do not call the PR repaired while any required check is failed, pending, skipped without justification, or missing.

### Phase 6 — Adversarial and independent reproduction

Adversarial tests must cover:
- empty/deleted/restored local DB;
- local head behind, ahead, or same sequence with different digest;
- malformed anchor response and anchor outage;
- process interruption before and after external CAS;
- duplicate and conflicting retries;
- concurrent acceptance attempts;
- approval-policy change between validation and commit;
- stale evidence from prior commit;
- CI queue, cancellation, duplicate run and contradictory result handling.

Independent reproduction must use a clean checkout and a separate execution environment or independently controlled run. Record environment, toolchain, exact SHA, commands, outputs and reviewer. A second job in the same workflow is not automatically independent reproduction.

### Phase 7 — TECT-X acceptance and report

The reviewer checks:
- exact SHA alignment across all required evidence;
- all required CI checks terminal and passing;
- FI-034 invariants and adversarial scenarios actually executed;
- no unresolved contradictory evidence;
- independent reproduction recorded, if claimed;
- assurance limits explicitly stated.

If any required item is missing, remain `BLOCKED` or `REVALIDATE`. Human approval is required for consequential actions. This agent does not merge.

## 6. Eventuality register — CI and governance

| ID | Trigger | Controller response | Acceptance evidence |
|---|---|---|---|
| FI-S01 | Ruff import ordering | Apply Ruff-specified import order | Ruff pass at final SHA |
| FI-S02 | Python test failure | Isolate failing test and preserve regression | Targeted suite pass |
| FI-S03 | Rust format failure | Format and inspect diff | fmt check pass |
| FI-S04 | Rust test failure | Diagnose and preserve test | cargo test pass |
| FI-S05 | Clippy failure | Fix warning without blanket suppression | Clippy pass |
| FI-S06 | Dependency failure | Distinguish dependency vs network/environment | Reproducible install |
| FI-S07 | Workflow config failure | Validate trigger, permissions, paths, commands | Intended jobs execute |
| FI-S08 | Mixed workflow outcomes | Track each workflow independently | All required checks pass |
| FI-S09 | Shared root cause | Build cause graph | All affected checks pass |
| FI-S10 | Regression reappears | Compare SHA, logs and environment | New exact-head pass |
| FI-S11 | Queued check | Bounded polling and escalation | Started or escalated |
| FI-S12 | Long-running check | Inspect progress and timeout policy | Terminal result |
| FI-S13 | Cancelled check | Determine cause and rerun | Replacement terminal result |
| FI-S14 | Skipped check | Verify requiredness and path filters | Required coverage proven |
| FI-S15 | Missing conclusion | Reconcile run/job/check state | Terminal result established |
| FI-S16 | New commit | Invalidate old evidence | Fresh checks for new SHA |
| FI-S17 | Duplicate conflicting runs | Compare event, attempt and SHA | Authoritative result justified |
| FI-S18 | External service unavailable | Bounded retry then escalate | No false pass |
| FI-S36 | Patch lacks log evidence | Block patch authorization | Causal evidence exists |
| FI-S37 | Competing hypotheses | Compare with falsifiable tests | Root cause supported |
| FI-S38 | Lint fix breaks behavior | Reject patch | Regression tests pass |
| FI-S39 | Unrelated file changes | Escalate scope | Reviewed scope justification |
| FI-S40 | Local-only pass | Require hosted reproduction | CI evidence at same SHA |
| FI-S41 | Earlier-SHA pass | Mark stale | Current-SHA run |
| FI-S42 | Failure unreproducible | Preserve uncertainty | Escalation or reproduction |
| FI-S43 | Independent disagreement | Escalate | Reconciled evidence |
| FI-S44 | Reviewer safety concern | Reopen verification | Concern dispositioned |
| FI-S45 | Tests pass, proof absent | Limit claim to software tests | No proof overclaim |
| FI-S46 | Merge requested while pending | BLOCK merge | Required checks terminal |
| FI-S47 | Merge requested with failures | BLOCK merge | All required checks pass |
| FI-S48 | Evidence complete | Permit human review | TECT acceptance record |

## 7. Evidence schema

Every evidence item should capture at minimum:

```json
{
  "task_id": "FI034-PR-1172",
  "scenario_id": "FI-S01",
  "commit_sha": "<full SHA>",
  "evidence_type": "ci_job|test|log|review|reproduction",
  "workflow_run_id": "<run id or null>",
  "job_id": "<job id or null>",
  "command": "<exact command>",
  "outcome": "PASS|FAIL|PENDING|SKIPPED|UNKNOWN",
  "artifact_or_log_ref": "<durable reference>",
  "toolchain": "<versions>",
  "recorded_at": "<UTC timestamp>",
  "reviewer": "<role or human identity>"
}
```

This is a conceptual record shape. Use the existing controller's actual schema and CLI; do not claim this JSON was accepted by the controller unless validated there.

## 8. Stop conditions

Stop and BLOCK/ESCALATE when:
- exact PR head cannot be established;
- a required workflow result cannot be retrieved;
- logs are insufficient to diagnose a failure;
- repair would weaken tests or bypass required checks;
- local/external anchor state cannot be safely reconciled;
- concurrent or crash behavior violates monotonicity;
- evidence is stale, conflicting, forged, or lacks provenance;
- a consequential action lacks explicit human authorization.

## 9. Completion report template

Report exact PR URL, branch, base SHA, final head SHA, changed files, root causes, patches, test commands/results, workflow run/job IDs, pending/failed checks, executed scenario IDs, independent reproduction evidence, TECT-X decision, assurance limits, and merge state.

Never report “fixed”, “verified”, “10/10”, “independently reproduced”, or “safe” without the corresponding evidence. A complete green CI set does not constitute a mathematical proof.

## 10. Executable scenario registry gate

The machine-readable catalogue is `docs/FI034_AGENTIC_SCENARIO_REGISTRY.json`. Validate it with:

```bash
python tools/validate_fi034_scenario_registry.py
python -m pytest tests/test_fi034_agentic_scenario_registry.py -q
```

The focused GitHub Actions workflow runs both commands in a dedicated `scenario-registry` job. The validator enforces exactly 48 unique IDs, explicit unmapped status, repository-contained candidate paths, and evidence references before any scenario can be marked PASS.

Important coverage semantics:
- `CANDIDATE_FILE_MAPPING` means only that a relevant test file or runtime command has been identified. It is not proof that the individual scenario is asserted by that file.
- `UNMAPPED` means no exact executable control was established.
- All initial execution statuses are `NOT_RUN`. The registry validator does not execute safety scenarios and does not infer completion from a passing validator.
- Scenario-specific test names/assertions, evidence-bound status updates, CI-state orchestration, signed provenance, isolated workers and independent reproduction remain separate implementation gates.
