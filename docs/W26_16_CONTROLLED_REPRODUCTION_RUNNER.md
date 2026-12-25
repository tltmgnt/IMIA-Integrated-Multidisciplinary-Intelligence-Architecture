# W26.16 — Opt-in controlled local reproduction runner

**Implementation:** Local runner API added; pending exact-head CI.  
**Scope:** Explicitly invoked execution of a previously verified W26.14 package, with W26.15 evidence capture.

## Behavior

`run_verified_reproduction(...)`:
1. Verifies the reproduction package against the supplied report, frozen manifest and artifact bytes before execution.
2. Requires an absolute executable path explicitly allowlisted by the caller.
3. Executes the package argument vector with `shell=False`, stdin disconnected, captured stdout/stderr and a finite timeout.
4. Requires the working directory and declared output files to resolve within the caller-designated workspace root.
5. Uses a minimal environment plus explicitly supplied string overrides.
6. Preserves output bytes and creates a W26.15 execution-evidence record, including process failures/timeouts.

The runner returns raw byte payloads alongside the digest record. Callers must persist those bytes and the record together, then verify them with W26.15 before issuing a reproduction receipt.

## Security and assurance boundaries

This is a local process runner, **not a sandbox**. It does not isolate filesystem, network, CPU, memory or kernel access; it does not authenticate the host, executable binary, operator, affiliation or timestamps; and it does not provision a reproducible environment. A caller-supplied allowlist is a local policy control, not independent authorization. The process can access resources available to the current operating-system account. Use a separately provisioned disposable VM/container with least privilege and network/filesystem restrictions for untrusted code.

A zero exit status is not scientific validation. The current runner does not parse or independently recompute the evaluation result; it records `completed_unassessed`. Independent reproduction requires the external reviewer to validate the output digest and protocol, and scientific claims remain subject to evidence review.

## Regression coverage

Tests cover allowlisted execution, shell-disabled argv invocation, workspace/output path escapes, timeout/failure preservation, positive timeout and fail-closed package verification. Mocked subprocess tests validate the runner contract but do not constitute an independent execution.
