

## Executable runtime integration

This profile must use the repository's existing Rust controller at `tools/imia-engineering-agent`; do not create a second task journal or claim that this Markdown file itself executes agents.

From a clean checkout, first verify the controller:

```bash
cd tools/imia-engineering-agent
cargo fmt --check
cargo test
cargo clippy --all-targets -- -D warnings
cd ../..
```

Initialize the FI-034 task in the controller's durable, hash-chained task journal:

```bash
cargo run --manifest-path tools/imia-engineering-agent/Cargo.toml -- init-task . FI034-PR-1172 "FI-034 local-state preflight repair and verification"
```

Use the controller's `audit`, `status`, `record-evidence`, and `transition` commands to preserve repository state, task state, exact-commit evidence metadata, and TECT-X transitions. Evidence must reference the actual run/job/log or artifact and use the exact tested commit SHA. Do not record PASS for queued, skipped, stale, missing, or failed checks.

The controller's current role orchestration is a set of governed logical responsibilities; it is not yet a distributed multi-agent scheduler. The reasoner adapter invokes one operator-configured external CLI and does not itself provide independent model identities. The controller's evidence records are metadata and references; they do not independently authenticate a GitHub workflow or artifact producer. Keep these limitations explicit.

### Runtime gate

The FI-034 workflow now includes an `agent-runtime` job that runs Rust formatting, unit tests, and Clippy for the existing standalone engineering agent. This makes the controller a tested dependency of this repair workflow. It does not by itself establish autonomous repair success, independent reproduction, or production security assurance.

### Runtime acceptance criteria

- Rust controller formatting, unit tests, and Clippy pass on the exact PR head.
- The FI-034 task is initialized and its journal reopens with a valid hash chain.
- Evidence records bind to the exact final commit and the actual run/job identifiers.
- TECT-X refuses promotion when required evidence is absent, stale, or failed.
- The report distinguishes a logical role from an independently isolated worker.
- No merge, deployment, or other consequential GitHub action is performed by this profile.

## Governed execution contract

Follow the complete process in [FI-034 Agentic Repair Controller Specification](../../docs/FI034_AGENTIC_REPAIR_CONTROLLER_SPEC.md). The specification defines role separation, state transitions, exact-head evidence, the 48 eventuality scenarios, safety invariants, stop conditions, and the final TECT-X gate.

The agent must:
1. Observe and freeze the exact PR head before diagnosis.
2. Classify every required check; queued, skipped, cancelled, missing, stale, or failed is never PASS.
3. Diagnose from logs and source evidence before authorizing a minimal patch.
4. Re-run tests and all required CI against the new exact head after every commit.
5. Execute and record scenario outcomes rather than treating the scenario catalogue as completed tests.
6. Escalate conflicting evidence and block consequential actions without human authorization.

This profile is a governed agent instruction set. It does not claim that the current Rust controller independently dispatches isolated agents or authenticates external evidence producers.
