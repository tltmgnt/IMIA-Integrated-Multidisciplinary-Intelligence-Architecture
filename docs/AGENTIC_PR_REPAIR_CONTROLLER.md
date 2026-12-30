# IMIA Agentic PR Repair Controller

**Status:** connected bounded controller, injected OpenAI-compatible model planner, and host-governed bubblewrap patch/test executor. No GitHub write, commit, push, merge, or scientific-claim promotion capability is enabled.

## Purpose

Turn CI failures into a repeatable, evidence-bound repair process. The controller accepts host-collected exact-head CI evidence, performs deterministic fail-closed classification, requests a structured model repair plan, and applies/tests that plan only in a disposable bubblewrap sandbox. It does not fetch GitHub evidence itself or treat generated patches, local tests, or green CI as accepted scientific or mathematical knowledge.

## Process

1. **Observe:** retrieve PR state, exact head SHA, workflow run, job, failed step, and raw logs.
2. **Bind evidence:** require the observed PR head and workflow head to equal the current PR head. Reject stale runs and malformed SHAs.
3. **Diagnose:** classify only known failure signatures. Unknown or ambiguous failures escalate instead of guessing.
4. **Plan:** the OpenAI-compatible planner receives bounded, redacted evidence and host-selected authorized source files; it returns diagnosis, root cause, competing/rejected hypotheses, changed paths, and a unified diff only.
5. **Authorize:** a separate host policy authorizes repository, PR, exact base SHA, path scope, file count, diff size, and expiry. The model cannot grant authorization.
6. **Patch:** the executor fetches only the exact shallow base commit into a disposable local repository, applies the patch under bubblewrap, and rejects unsafe paths, mode changes, symlinks, binary patches, and out-of-scope changes.
7. **Test:** host-selected argv only is run in a network-unshared, cleared-environment bubblewrap sandbox with no credentials mounted, resource/output/time bounds, and no unsandboxed fallback.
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


## Connected model and sandbox runtime

Implementation is in `src/imia/pr_repair_runtime.py`.

- `OpenAICompatibleRepairPlanner` uses HTTPS only, a host-held `IMIA_MODEL_API_KEY` by default, bounded request/response sizes, bounded time, no redirects, and redaction of common secret-like patterns in logs and source context.
- The model response schema is strict. The model cannot add command argv, credentials, network policy, branch names, commits, pushes, or merge actions.
- `BubblewrapRepairExecutor` requires bubblewrap. It fetches only the authorized exact base commit at depth 1 into a disposable local repository, removes the remote, mounts only required system paths read-only plus the disposable workspace read-write, clears the environment, unshares network/PID/IPC/UTS namespaces, and applies CPU/process/file/address-space/open-file limits.
- Host-selected test argv is validated against the reviewed executable allowlist. Commands run without a shell. Failure and timeout results are retained in the returned local receipt.
- `plan_and_execute_repair` composes the deterministic classifier, model planner, host authorization, and sandbox executor. Unknown failure signatures escalate without invoking the model.
- `evaluate_independent_repair_acceptance` delegates to the existing TECT-X exact-head check and independent-review policy.

Example host wiring (the authorization object and argv are created by trusted host code, never by the model):

```python
planner = OpenAICompatibleRepairPlanner(
    endpoint="https://api.example/v1/chat/completions",
    model="approved-model",
)
executor = BubblewrapRepairExecutor(timeout_seconds=600)
result = plan_and_execute_repair(
    repository_root=repo_root,
    evidence=exact_head_failure_evidence,
    authorization=host_authorization,
    planner=planner,
    executor=executor,
    host_selected_test_argv=(("python", "-m", "pytest", "-q", "tests/test_target.py"),),
    now=host_observed_time,
)
```

A `SANDBOX_TESTED_UNVERIFIED` result is local candidate evidence only. A separate reviewer and fresh remote CI must bind to the resulting PR commit SHA. The executor does not create that commit or submit it to GitHub. The component-local eventuality inventory is in `PR_REPAIR_RUNTIME_EVENTUALITY_MATRIX.md` and its schema-validated catalog; its REPAIR IDs remain UNCLASSIFIED in the canonical E001-E160 taxonomy until reviewed mapping.

The focused workflow `.github/workflows/agentic-repair-runtime.yml` installs bubblewrap and runs the planner, orchestrator, catalog, and real sandbox integration tests. Results remain pending until the exact PR head's job logs are inspected.
