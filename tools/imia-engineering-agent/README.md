# IMIA Ω Standalone Agentic Engineering & Verification Agent

A standalone Rust controller for repeatable, evidence-gated repository engineering. It can audit a local Git checkout, run a deliberately narrow verification allowlist, and hand a task plus repository audit to an externally installed AI-agent CLI.

The controller does **not** bundle a model, acquire credentials, silently modify files, or claim correctness from a green command. The model/agent CLI is an explicit external dependency.

## Requirements

- Rust toolchain (edition 2021)
- Git
- Optional: a local AI coding-agent CLI configured through `IMIA_REASONER_COMMAND`

## Build and run

From this directory:

```bash
cargo build --release
cargo test
cargo run -- audit /path/to/IMIA
cargo run -- verify /path/to/IMIA
```

Connect an installed model/agent CLI (example command name is illustrative; install and configure your own provider):

```bash
IMIA_REASONER_COMMAND="your-agent-cli --print" cargo run -- reason /path/to/IMIA "Diagnose the failing PR checks and propose the smallest repair"
```

The controller sends the agent a task and a current repository audit over standard input. It inherits stdout/stderr. Provider-specific flags and authentication remain the operator's responsibility.

## Safe verification commands

```bash
cargo run -- run-check /path/to/IMIA git diff --check
cargo run -- run-check /path/to/IMIA cargo fmt --check
cargo run -- run-check /path/to/IMIA cargo test
cargo run -- run-check /path/to/IMIA cargo test --workspace
cargo run -- run-check /path/to/IMIA cargo clippy -- -D warnings
cargo run -- run-check /path/to/IMIA lake build
cargo run -- run-check /path/to/IMIA pytest
cargo run -- run-check /path/to/IMIA python -m pytest
```

Only the exact command shapes in the allowlist are accepted. Arbitrary shell strings, pipes, redirects, and compound commands are not executed. Extend the allowlist only with reviewed, deterministic checks.

## Operational boundaries

- Default behavior is inspect/propose/verify, not auto-commit.
- The agent must work on a dedicated branch and record the starting HEAD.
- No force-push, merge, PR approval, PR close, release publication, secret access, or branch-protection changes.
- A model proposal is not an implementation, a test result, a proof, or an approval.
- Before any code edit, preserve the baseline and identify the exact failure.
- After each repair, run targeted regression checks, then the relevant broader suite.
- Preserve failures and inconclusive outcomes in the evidence record.
- Human approval is required before publishing a PR, requesting review, changing PR readiness, or performing other consequential GitHub actions.

See [../../docs/AGENTIC_ENGINEERING_PROCESS.md](../../docs/AGENTIC_ENGINEERING_PROCESS.md) for the full process and [../../docs/AGENTIC_ENGINEERING_AGENT_ARCHITECTURE.md](../../docs/AGENTIC_ENGINEERING_AGENT_ARCHITECTURE.md) for the component model.
