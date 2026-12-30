# Model-backed PR repair and host sandbox runtime

**Status:** Runtime adapter implemented. Deployment remains host-configured and unverified until a trusted model endpoint, authorization issuer, disposable checkout, and bubblewrap runtime are supplied.

## Connected lifecycle

1. AgenticRepairRuntime invokes the existing assess_repair(RepairEvidence) controller itself. It verifies PR/workflow head identity and classifies the observed failure; BLOCK or ESCALATE dispositions stop before any model call.
2. ModelBackedRepairPlanner sends the bounded diagnosis, exact-head evidence, allowlisted paths, and bounded source context to a model transport.
3. The model returns a JSON patch proposal. The planner rejects malformed output, duplicate paths, missing rationales, and paths outside the intersection of controller and host allowlists.
4. BubblewrapSandboxExecutor requires a trusted host authorization verifier, a live PR-state/head verifier, an exact-base clean disposable Git worktree, a host-selected test argv, and an available bubblewrap executable.
5. The executor validates file hashes and patch limits through validate_proposal, applies the proposed UTF-8 contents, and runs only the host-selected test command inside bubblewrap with all namespaces unshared, network unavailable, a temporary /tmp, explicit read-only runtime roots, and a minimal environment.
6. The result records the base SHA, proposal and patch digests, test exit code, output digests, sandbox profile, and completion time.

## Model endpoint configuration

OpenAICompatibleTransport accepts an API key, model name, and HTTPS-compatible chat-completions base URL. The caller should read credentials from the trusted host's secret manager and pass them only to the model transport. The sandbox receives neither the model key nor the host process environment. The model is a proposer, not an authority: it cannot choose test commands, expand file scope, authorize itself, commit, push, or merge.

## Host requirements and trust boundary

- The host must issue and cryptographically verify HostAuthorization before execution. The verifier is injected; a caller-created authorization object alone is not trusted. A separate live-target verifier must re-read the PR and confirm it remains open at the exact authorized head immediately before applying the patch.
- The host must prepare a disposable, clean worktree at the exact authorized PR head. The runtime refuses dirty or stale worktrees. Source context must be sanitized by the host before it is sent to the model.
- Install bubblewrap and explicitly configure read-only runtime roots needed by the host-selected test executable. The default roots are /usr, /bin, /lib, and /lib64; missing roots are skipped. The executor never falls back to unsandboxed subprocess execution.
- The workspace is writable to the test process. The host must provision it without secrets and discard it after execution. The executor does not provide a container image, kernel hardening, resource cgroups, durable storage, or remote attestation.
- Authorization authenticity is only as strong as the injected host verifier. The local result is a host-generated execution record, not a cryptographically signed remote attestation.
- Test commands are fixed by trusted host policy and passed as argv; model-generated shell commands are not accepted.
- A nonzero test exit is a failed validation. A zero exit is only test evidence for that workspace and command; it is not independent review, merge approval, or scientific proof.

## Non-goals

This increment does not write Git commits, push branches, create PRs, merge, or claim that a model call or sandbox run has occurred in this repository. It provides the connected runtime and tests using a fake model transport and a mocked bubblewrap process. Actual deployment requires host credentials, authorization service, sandbox installation, and live integration validation.

## Tests

```bash
python -m pytest tests/test_pr_repair_runtime.py -q
python -m pytest tests/test_pr_repair_agent.py tests/test_pr_repair_orchestrator.py -q
```


The stacked PR is gated by `.github/workflows/pr-repair-runtime.yml`, which runs Ruff and the focused controller, governance, and runtime test suites on the exact pull-request head.
