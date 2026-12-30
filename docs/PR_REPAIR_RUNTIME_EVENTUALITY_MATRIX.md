# Agentic repair runtime — eventuality matrix

This matrix scopes the model-planner and bubblewrap executor increment. It is a maintained local overlay, not a claim that every future event is known. REPAIR IDs are not canonical E001-E160 IDs; canonical_event_id remains UNCLASSIFIED pending reviewed taxonomy mapping. Status refers to implementation plus executable test evidence; CI results remain commit-specific.

| Event ID | Trigger / precondition | Expected handling and state | Evidence / failure response | Recovery / terminal disposition | Executable test / governance |
|---|---|---|---|---|---|
| REPAIR-PLAN-001 | HTTPS model endpoint configured | Send bounded JSON request; receive structured plan | Request/response bounds; malformed response => BLOCKED | Retry only under host policy; BLOCKED | planner contract tests; host owns endpoint |
| REPAIR-PLAN-002 | API credential missing | Do not call model | No credential read from repository; BLOCKED | Configure host secret; BLOCKED | test_planner_fails_closed_on_missing_credentials |
| REPAIR-PLAN-003 | HTTP redirect or transport error | Reject redirect / transport failure | No cross-origin credential forwarding; BLOCKED | Operator repairs endpoint; BLOCKED | transport implementation; dedicated redirect test pending |
| REPAIR-PLAN-004 | Model returns extra fields or invalid JSON | Reject nonconforming plan | Preserve bounded diagnostic; no patch application | Re-prompt or escalate; BLOCKED | strict schema test coverage partial |
| REPAIR-PLAN-005 | Model includes commands, credentials, or policy changes | Reject unknown fields; model cannot select commands | No execution; BLOCKED | Host reissues constrained plan; BLOCKED | test_planner_rejects_path_escape_and_model_selected_commands |
| REPAIR-PLAN-006 | Model patch targets traversal/protected/unapproved path | Reject before sandbox | Path list must match diff headers and host allowlist | Human expands authorization or rejects; BLOCKED | test_path_policy_rejects_protected_and_unapproved_files |
| REPAIR-PLAN-007 | Model patch exceeds byte limit or is binary | Reject patch | Bounded payload and diff parser; BLOCKED | Produce smaller text patch; BLOCKED | implementation present; boundary tests pending |
| REPAIR-SBX-001 | Bubblewrap unavailable | Never fall back to unsandboxed execution | Explicit launch error; BLOCKED | Install supported runtime; BLOCKED | executor constructor; integration test environment-gated |
| REPAIR-SBX-002 | PR head differs from host authorization | Refuse execution | Exact SHA mismatch; BLOCKED | Re-observe and obtain new authorization; BLOCKED | evidence freshness test coverage partial |
| REPAIR-SBX-003 | Disposable worktree cannot be created | Stop before patch | Preserve clone error; ERROR | Retry clean worktree; ERROR | implementation present; injection test pending |
| REPAIR-SBX-004 | Patch preflight/apply fails | Stop before tests | Preserve sandbox output; ERROR | Correct plan and re-authorize; ERROR | implementation present; injection test pending |
| REPAIR-SBX-005 | Sandbox network isolation cannot be established | Fail closed; no host execution fallback | bwrap nonzero/error; BLOCKED | Host repairs sandbox capability; BLOCKED | real bubblewrap integration workflow |
| REPAIR-SBX-006 | Host-selected test fails or times out | Record TEST_FAILED; do not promote | Exact argv, exit code, bounded output; FAIL/TIMEOUT | Preserve failure and diagnose; terminal failed attempt | real bubblewrap integration test |
| REPAIR-SBX-007 | Output exceeds configured file limit | Terminate/fail command | Resource-limit exit captured; RESOURCE_LIMIT | Reduce output or adjust host limit; INCONCLUSIVE | RLIMIT_FSIZE implementation; injection test pending |
| REPAIR-SBX-008 | Test command is not host-allowlisted | Reject before launch | Model cannot supply argv; BLOCKED | Host selects approved test; BLOCKED | test_executor_rejects_model_controlled_or_unsafe_test_commands |
| REPAIR-SBX-009 | Concurrent attempts target same PR | Each attempt uses a separate disposable clone | Distinct temp workspaces; no shared mutable checkout | Discard losing candidate; INTERRUPTED | no shared workspace; concurrency test pending |
| REPAIR-SBX-010 | Host process interrupted | Temporary workspace cleanup by OS/tempdir | No commit/push performed; INTERRUPTED | Recreate from pinned base and replay; INTERRUPTED | context-managed temporary directory; restart test pending |
| REPAIR-VERIFY-001 | Tests pass in sandbox | Return TESTS_PASSED for diff digest only | No exact remote-head or theorem claim | Submit patch through separately authorized review flow; UNVERIFIED | real bubblewrap integration test |
| REPAIR-VERIFY-002 | Fresh CI or independent review absent/stale | TECT-X returns REVALIDATE/BLOCK | Exact resulting SHA required | Obtain fresh exact-head CI and distinct reviewer; UNVERIFIED | evaluate_independent_repair_acceptance; tests pending |
| REPAIR-VERIFY-003 | Reviewer equals implementation worker | Reject self-review | Distinct reviewer identity required | Independent reviewer required; BLOCKED | inherited orchestrator self-review test |
| REPAIR-VERIFY-004 | Source/dependency changes after validation | Invalidate affected evidence | Rebind all checks to resulting SHA; REVALIDATE | Re-run impacted checks; REVALIDATE | exact-head acceptance contract |
| REPAIR-UNKNOWN-001 | Unrecognized model/runtime/sandbox event | Preserve diagnostic and escalate | Explicit unclassified disposition; never PASS | Add event and regression test; ESCALATE | unknown-event record adapter pending |

## Coverage interpretation

- The tests in tests/test_pr_repair_runtime.py exercise planner contracts, authorization boundaries, and a real bubblewrap patch-and-test path when the runtime is available.
- tests/test_pr_repair_orchestrator.py exercises authorization, receipts, exact-head checks, self-review rejection, and hash-chain tampering.
- Rows marked pending are known gaps, not covered events. A documentation row is not executable coverage.
- The model planner is not an authority. Host-selected argv, path authorization, exact base SHA, no-network sandbox policy, and independent review remain separate controls.
- The executor returns local test evidence only. It does not commit, push, merge, establish a GitHub check, prove a theorem, or establish scientific reproduction.
