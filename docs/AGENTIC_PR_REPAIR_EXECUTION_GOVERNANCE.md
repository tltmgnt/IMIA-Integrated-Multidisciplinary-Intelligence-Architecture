# Agentic PR Repair — Execution Governance Increment

This increment adds executable host-policy primitives for the repair lifecycle. It is not a claim that an LLM, container runtime, GitHub write adapter, or independent reviewer has been deployed.

## Controls implemented

- Time-bounded, human-issued authorization bound to repository, PR, exact base commit, path allowlist, file count, and diff-size limits.
- Path traversal, duplicate paths, protected metadata/credential paths, invalid content digests, and out-of-scope changes rejected before execution.
- Execution receipts bound to proposal ID, base SHA, worker identity, resulting SHA, sandbox profile, network-disabled attestation, and no-secrets attestation.
- TECT-X software-repair acceptance requires every named check to pass on the exact resulting SHA and an independent reviewer distinct from the implementation worker.
- Acceptance explicitly returns `ACCEPT_SOFTWARE_REPAIR_ONLY`; it is not merge approval, theorem proof, or scientific acceptance.
- Canonical JSON SHA-256 hash chain detects event alteration, reordering, and predecessor substitution.

## Interfaces

- `src/imia/pr_repair_orchestrator.py`
- `tests/test_pr_repair_orchestrator.py`

The caller must obtain authorization from a trusted host, run the worker in a genuinely isolated environment, independently validate the sandbox attestations, persist the hash-chain records durably, and obtain reviewer identity from a trusted source. A boolean attestation supplied by an untrusted worker is not proof of isolation.

## Tests

```bash
python -m unittest tests.test_pr_repair_orchestrator
```

The test suite covers authorization expiry and scope, traversal/protected paths, patch limits, receipt binding, exact-head acceptance, self-review rejection, and audit-chain tampering.


## Follow-on runtime connection (PR #1196)

The original PR #1192 increment above added policy primitives only. The stacked follow-on adds the actual injected model planner and bubblewrap executor in `src/imia/pr_repair_runtime.py`. It preserves the same authority boundary: the model returns diagnosis and a diff only; the host supplies authorization, exact base SHA, path budget, test argv, timeout, and sandbox policy. The executor requires bubblewrap, uses a disposable depth-1 exact-commit repository with no remote, disables network and clears environment, and does not mount host credentials. It does not commit, push, or merge. Local sandbox tests remain UNVERIFIED until fresh remote exact-head CI and distinct independent review pass.
