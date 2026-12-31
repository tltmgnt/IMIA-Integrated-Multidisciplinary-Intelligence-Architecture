# IMIA ChatGPT-style GitHub repair workflow

## Purpose

This workflow turns a user-designated GitHub PR into an evidence-driven engineering conversation with durable state. It mirrors the useful stages of a ChatGPT-assisted repair session—understand the request, inspect the repository, diagnose from evidence, propose a bounded change, execute in an isolated environment, validate, communicate, and continue—without treating model output as authority.

The implementation is split across existing components:

- `pr_repair_agent.py`: deterministic evidence gate and failure triage.
- `pr_repair_runtime.py`: constrained model planning and bubblewrap sandbox execution.
- `pr_repair_orchestrator.py`: host authorization, patch-scope, execution-receipt and independent-review policy.
- `tect_pr_repair.py`: multi-role review coordination and disagreement handling.
- `github_repair_workflow.py`: GitHub-facing PR/check observation, E097–E105 evidence recording, status communication and head revalidation.
- `ueee_ci_governance_events.py`: E097–E110 event contracts.
- `research_event_store.py`: append-only SQLite hash-chained audit journal.

## Conversation-to-engineering loop

1. **Intake:** resolve the exact repository and PR from the user's request. Preserve user constraints and ask only for genuinely missing authorization or target information.
2. **Repository reconnaissance:** read PR metadata, base/head SHAs, changed files, commit history, repository instructions, related source/tests/docs, and dependency PRs.
3. **CI observation:** enumerate checks for the exact PR head. Retrieve failed job logs and preserve job/run/artifact identifiers. Distinguish queued, in-progress, failed, cancelled, timed out, skipped, stale and missing checks.
4. **Diagnosis:** build a failure ledger with source location, exact failing step, observed output, causal hypotheses, rejected hypotheses, confidence and unresolved questions. Unknown causes escalate; no speculative patch.
5. **Repair proposal:** produce a minimal diff, allowed-path list, regression test, test commands selected by the host, expected outcomes, risk and rollback plan.
6. **Authorization:** host policy binds actor, repository, PR, exact head SHA, allowed paths, file/diff limits and expiry. Authorization is not inferred from a user asking for a diagnosis.
7. **Sandbox execution:** model returns a diagnosis and patch only. The host applies it in a disposable, network-isolated, secret-free bubblewrap workspace and runs host-selected commands. No fallback to unsandboxed execution.
8. **Independent review:** a different worker/reviewer checks the patch, tests, trust boundaries and exact candidate SHA. Self-review is rejected.
9. **Remote validation:** submit only through a separately authorized GitHub adapter. Re-read PR head immediately before a write; use expected-head compare-and-swap. Any head change invalidates earlier CI and review receipts.
10. **Communication:** update the PR with a concise evidence-linked report, changed files, tests, check status, blockers and next action. Use an idempotent comment marker; never claim a queued check passed.
11. **TECT-X governance:** ACCEPT / REJECT / REVALIDATE / ESCALATE / BLOCK applies to the software-repair dossier only. Human approval and repository branch protection govern consequential GitHub actions.
12. **Continuity:** append every observation and decision to ResearchEventStore. On restart, verify the chain and re-read live GitHub state before resuming.

## State machine

`INTAKE → OBSERVE → DIAGNOSE → PLAN → AUTHORIZE → SANDBOX_REPAIR → TEST → INDEPENDENT_REVIEW → REMOTE_CI → COMMUNICATE → GOVERN`

Any phase may end in `BLOCKED` or `ESCALATE`. A new head SHA sends the workflow back to observation and invalidates downstream evidence. A successful local sandbox run is `SANDBOX_TESTED_UNVERIFIED`, not a completed repair.

## GitHub adapter contract

`GitHubRepairPort` is a host-owned interface. Its implementation must:

- use least-privilege read permissions by default;
- separately gate pull-request comment and branch-write permissions;
- never expose credentials to the model or repository content;
- return the repository, PR number, base/head SHA and branch identity;
- return check run identity and the commit SHA each check tested;
- preserve job-log artifact identity and diagnostic content;
- implement comment upsert using the supplied stable marker;
- enforce expected-head compare-and-swap for any authorized write;
- never merge, approve, close, alter branch protection or promote claims.

The current `run_github_repair_observation` implementation is read-oriented except for optional status comments, which are disabled by default. It records E097–E105 through the E097–E110 event classifier and appends a workflow summary receipt. It does not yet implement an authenticated GitHub REST transport, branch patch submission, commit creation, or merge.

## Event and evidence requirements

- Exact-head success is E097 only when the workflow's commit equals the observed PR head.
- Failed checks require retained log identity and a diagnostic (E098).
- Queued/cancelled/timed-out/skipped states remain distinct (E099–E102).
- Missing checks, stale runs and a moving head are E103–E105.
- E106–E110 are handled by the event classifier for concurrent conflicts, branch-protection rejection, premature merge attempts, infrastructure outages and workflow trust-boundary changes.
- Idempotent retries may return the original receipt; a conflicting retry with the same identity is rejected.
- Event storage integrity is not source authentication, workflow authenticity, scientific truth, mathematical proof or TECT-X acceptance.

## Required validation

Run focused tests and lint:

```bash
ruff check src/imia/github_repair_workflow.py src/imia/ueee_ci_governance_events.py tests/test_github_repair_workflow.py tests/test_ueee_ci_governance_events.py
pytest -q tests/test_github_repair_workflow.py tests/test_ueee_ci_governance_events.py
pytest -q tests/test_pr_repair_agent.py tests/test_pr_repair_orchestrator.py tests/test_pr_repair_runtime.py tests/test_tect_pr_repair.py
```

The real bubblewrap integration test must run on a host with bubblewrap available; a skipped integration test is not a pass. Then require fresh GitHub Actions for the exact PR head and independent review.

## Non-negotiable boundaries

- No automatic merge or self-approval.
- No force-push, history rewrite, secret modification, workflow-permission escalation or branch-protection weakening.
- No claim-state transition, evidence promotion, theorem proof, scientific truth or TECT-X acceptance based solely on CI.
- Unknown or contradictory evidence is BLOCKED or ESCALATE, not averaged into a score.
- A 10/10 score is an acceptance outcome only after every required gate is implemented and independently evidenced; it is never a target label applied in advance.
