# IMIA Agentic PR Repair Controller

**Status:** bounded controller foundation; no autonomous LLM, source mutation, push, or merge capability is enabled by this module.

## Purpose

Turn CI failures into a repeatable, evidence-bound repair process. The controller is designed to be called by a future GitHub/model execution adapter. It does not treat generated patches or green CI as accepted scientific or mathematical knowledge.

## Process

1. **Observe:** retrieve PR state, exact head SHA, workflow run, job, failed step, and raw logs.
2. **Bind evidence:** require the observed PR head and workflow head to equal the current PR head. Reject stale runs and malformed SHAs.
3. **Diagnose:** classify only known failure signatures. Unknown or ambiguous failures escalate instead of guessing.
4. **Plan:** produce a minimal repair hypothesis, allowed file paths, and required validation suite.
5. **Authorize:** a separate host policy must authorize the target branch, file scope, and patch. This controller never grants write permission.
6. **Patch:** a separately sandboxed worker proposes the smallest diff. No secrets or production credentials enter the worker.
7. **Test:** run the targeted test, relevant module, full repository suite, and required static/security checks.
8. **Re-observe:** fetch the new PR head and fresh workflow run; discard evidence from any earlier SHA.
9. **Independent review:** inspect diff, regression tests, security boundaries, and test output.
10. **TECT-X disposition:** ACCEPT only the software repair scope when all required exact-head checks and independent review pass; otherwise REVALIDATE, REJECT, ESCALATE, or BLOCK. Merge remains a separate human-authorized action.

## State transitions

| State | Entry condition | Permitted next state |
|---|---|---|
| OBSERVE | PR and CI metadata collected | EVIDENCE_GATE |
| EVIDENCE_GATE | PR open; valid, matching head/run SHAs; failure logs present | DIAGNOSIS or BLOCK |
| DIAGNOSIS | Deterministic signature recognized | BOUNDED_REPAIR or ESCALATE |
| BOUNDED_REPAIR | Patch scope and tests declared | SANDBOX_EXECUTION (external adapter) |
| SANDBOX_EXECUTION | Host-authorized isolated worker returns diff | VALIDATION |
| VALIDATION | Targeted and full checks run on resulting commit | INDEPENDENT_REVIEW |
| INDEPENDENT_REVIEW | Reviewer checks exact diff and evidence | ACCEPT / REJECT / REVALIDATE / ESCALATE |
| ACCEPT | Exact-head software checks pass; no stale evidence | Human-controlled merge decision |

Any head change invalidates downstream evidence. Missing logs, skipped checks, unknown signatures, unsafe path scope, and incomplete test results fail closed.

## Current incident: PR #1189

The M51 workflow failed two parametrized cases in `tests/test_cnf_event_handlers.py::test_unverifiable_artifacts_are_rejected`. The handler already rejects invalid artifact references; its error omitted the expected `content-addressed` phrase. The minimal repair is diagnostic-only and preserves the SHA-256 allowlist and fail-closed rejection.

The agent's deterministic classifier emits `ERROR_CONTRACT_MISMATCH`, limits the proposed source scope to `src/imia/cnf_event_handlers.py` and its regression test, and requires targeted, module, full-suite, exact-head CI, and independent diff review.

## Implementation

- `src/imia/pr_repair_agent.py`: immutable evidence model and fail-closed assessment controller.
- `tests/test_pr_repair_agent.py`: stale-head, closed-target, missing-log, unknown-failure, and known-contract regression tests.

Run:

```bash
python -m unittest tests.test_pr_repair_agent
```

## Assurance boundary

This is an orchestration/controller foundation, not a deployed autonomous coding agent. An LLM planner, GitHub read/write adapter, sandbox executor, durable event-store adapter, and independent worker are not implemented here. The controller only classifies supplied evidence and emits a non-mutating plan. CI success establishes only the tested software scope; it is not a theorem proof, scientific validation, or authorization to merge.
