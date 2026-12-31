# IMIA Ω∞ Agentic Pull Request Repair — Operator Runbook

## Purpose

This operator workflow composes the repository's existing repair controller, constrained model planner, isolated bubblewrap executor, host authorization policy, TECT-X review coordination, GitHub observation workflow, E097–E110 event contracts and append-only ResearchEventStore. It avoids creating parallel authorities.

Agent profile: `.github/agents/imia-omega-pr-repair.agent.md`

## Start a repair

In a GitHub Copilot agent-enabled coding session, select **IMIA Ω∞ PR Repair and Validation Agent** and provide the exact PR URL:

```text
Repair and validate https://github.com/tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture/pull/NNNN using IMIA Ω∞. Inspect live PR state, full diff, exact-head checks and failed job logs first. Preserve branch history. Do not merge.
```

The agent must inspect the live target first. A merged/closed PR is immutable. Follow-up work requires a new branch/PR and explicit scope.

## Execute a real read-only GitHub observation

The repository now includes a concrete REST adapter and CLI. Use a read-only GitHub token; this command observes the live PR, enumerates exact-head check runs, resolves failed jobs, fetches bounded job logs without forwarding the API bearer token across redirects, and appends the observations to ResearchEventStore. It does not post comments or mutate GitHub.

```bash
export GITHUB_TOKEN=... # read-only repository and Actions permissions
python scripts/run_github_pr_repair_observation.py \\
  --repo tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture \\
  --pr 1228 \\
  --required-check check \\
  --required-check real-lean \\
  --session pr-1228-repair \\
  --workflow-id pr-1228-observation-001 \\
  --event-store .researchos/pr-repair-events.sqlite
```

Repeat `--required-check` for the repository's complete required-check policy. A BLOCKED report is a valid observation outcome, not a successful repair. Keep the SQLite database and any retained log artifacts under the host's approved evidence-retention policy; do not commit credentials or sensitive logs.

## Existing components

| Component | Responsibility |
|---|---|
| `pr_repair_agent.py` | Evidence freshness gate and deterministic failure triage |
| `pr_repair_runtime.py` | Strict model plan, bounded patch and bubblewrap execution |
| `pr_repair_orchestrator.py` | Host authorization, allowed paths, receipts and exact-head acceptance |
| `tect_pr_repair.py` | Multi-role challenge and governance disposition |
| `github_repair_workflow.py` | GitHub observation and repair-event workflow |
| `ueee_ci_governance_events.py` | E097–E110 CI governance contracts |
| `research_event_store.py` | Append-only event and audit history |
| `collect_pr_repair_evidence.py` | Read-only GitHub evidence collection |

Do not bypass these contracts or introduce a second event/evidence authority.

## State machine

`INTAKE → OBSERVE → EVIDENCE_GATE → TGA_Ω_DIAGNOSIS → PLAN → AUTHORIZE → SANDBOX_REPAIR → LOCAL_VERIFY → REMOTE_EXACT_HEAD_VERIFY → INDEPENDENT_REVIEW → INDEPENDENT_REPRODUCTION → TECT_X_GOVERNANCE → CONTINUITY`

Any phase may end BLOCKED or ESCALATE. A new head SHA invalidates later receipts and returns the run to OBSERVE.

## Mandatory gates

1. **Target integrity:** repository, PR, branch, base/head SHA and lifecycle are exact.
2. **Evidence integrity:** complete diff/logs; every workflow result bound to observed head.
3. **Causal diagnosis:** failure reproduced or root cause supported; unknown causes escalate.
4. **Authorization:** host actor, exact SHA, allowed paths, file/diff limits and expiry.
5. **Sandbox:** disposable bubblewrap workspace, network disabled, no secrets mounted.
6. **Local verification:** regression, module, adversarial and integration tests; skips remain visible.
7. **Remote verification:** required workflows pass on exact candidate PR head.
8. **Independent review/reproduction:** separate reviewer and clean worker report on same SHA.
9. **TECT-X:** accept only software-repair scope; no scientific claim promotion.
10. **Continuity:** preserve failures, rejected hypotheses, receipts, residual risks and curriculum lessons.

## GitHub write boundary

The existing observation workflow is not blanket write authorization. The model planner and bubblewrap executor do not push commits, create PRs, merge, approve, close, or change repository settings. Deployment needs a separately permissioned host GitHub adapter with expected-head compare-and-swap before branch writes can be enabled. Without it, the agent may inspect, diagnose and produce a sandbox-tested patch handoff, but must not claim remote mutation.

Merging and other consequential GitHub actions remain separate human-authorized operations.

## Validation commands

```bash
ruff check src/imia/pr_repair_agent.py src/imia/pr_repair_orchestrator.py src/imia/pr_repair_runtime.py src/imia/tect_pr_repair.py src/imia/github_repair_workflow.py
pytest -q tests/test_pr_repair_agent.py tests/test_pr_repair_orchestrator.py tests/test_pr_repair_runtime.py tests/test_tect_pr_repair.py tests/test_github_repair_workflow.py tests/test_github_repair_adapter.py tests/test_ueee_ci_governance_events.py
```

The real bubblewrap integration must execute on a host where bubblewrap is installed. A skipped integration is NOT PASS. Then inspect fresh GitHub Actions for the exact candidate head and a separate review receipt.

## M1–M12 roadmap

| Milestone | Deliverable | Status of this increment |
|---|---|---|
| M1–M7 | Evidence, event, TECT, provenance and assurance foundations | Existing components reused; not re-certified here |
| M8 | Typed agent/model integration and bounded tools | Existing planner/runtime reused |
| M9 | Governed repair execution, failure handling and recovery | Supervisor profile and process documented |
| M10 | Authorization, security and independent governance | Existing host authorization/sandbox policy reused |
| M11 | Operator interface and deployment integration | Agent profile added; production GitHub write adapter remains deployment-dependent |
| M12 | Exact-head end-to-end acceptance and independent reproduction | Pending exact-head execution and independent review |

**This increment creates an agent instruction profile and repeatable operator process. It does not itself demonstrate an autonomous repair run or complete M1–M12 acceptance.**
