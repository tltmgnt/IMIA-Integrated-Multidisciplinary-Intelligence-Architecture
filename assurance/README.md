# IMIA Ω∞ Assurance Orchestrator v1

A Rust-first, provider-independent assurance controller for reproducible repository verification. It coordinates independent command adapters and enforces commit identity, evidence retention, gate completeness, independent-agent separation, and a fail-closed certification decision.

## Status and boundaries

This is an executable orchestration foundation, not an autonomous theorem prover or a 10/10 certification. The repository currently uses Python for much of its application code and Lean for formal verification; this crate is an additive Rust assurance controller. It does not replace existing Python functionality or Lean proofs. Agent commands are explicit adapters; this release does not call an LLM provider or autonomously author/merge repairs.

A command exit code is process evidence only. It does not prove mathematical correctness, statement fidelity, semantic equivalence, or scientific truth. Governance remains an explicit human-reviewed gate.

## Build and test

```bash
cargo test --manifest-path assurance/Cargo.toml
cargo run --manifest-path assurance/Cargo.toml -- plan
```

## Configure and run

Copy `gates.example.tsv` to a private/local `gates.tsv`, then configure each command for the repository under test. Each non-comment line has six tab-separated fields:

1. gate ID
2. unique agent identity
3. working directory relative to repository root
4. executable
5. semicolon-separated arguments (no shell expansion)
6. whether the result is independently produced (`true`/`false`)

Run against an exact full commit SHA:

```bash
cargo run --manifest-path assurance/Cargo.toml -- run /path/to/checkout FULL_40_CHAR_SHA gates.tsv assurance-report.json
```

The runner checks `git rev-parse HEAD` before executing any agent. A mismatch stops execution. Each command receives `IMIA_ASSURANCE_COMMIT` and `IMIA_ASSURANCE_AGENT` environment variables. Standard output and error are retained in per-gate logs beside the report. No shell is invoked.

The example config is illustrative. In particular, adversarial, differential and axiom-audit test paths are future integration points and must exist and be reviewed before use. The governance gate is manual; do not invent a passing command for it. A complete certification requires all eight gates, including independently reviewed governance evidence.

## Gates and weights

| Gate | Weight |
|---|---:|
| Repository identity | 10 |
| Clean-room reproduction | 15 |
| Lean formal | 15 |
| Rust validation | 10 |
| Adversarial | 15 |
| Differential | 10 |
| Axiom audit | 10 |
| Governance | 15 |
| **Total** | **100** |

All gates are critical. Missing evidence is pending, failed evidence blocks certification, and stale-commit evidence is rejected. Clean-room, adversarial, differential, and governance evidence must be marked independent. The core library provides a uniqueness validator for independent agent identities.

## Eventuality response policy

| Event | Response |
|---|---|
| HEAD changes | Invalidate all evidence and restart |
| Lean/test failure | Freeze promotion and diagnose |
| Parser disagreement | Preserve and minimize counterexample |
| Incomplete axiom audit | Block and complete audit |
| Missing artifact | Reproduce or retrieve; do not infer |
| Agent disagreement | Independent adjudication |
| Environment mismatch | Compare pinned environment |
| Repair changes theorem assumptions | Require mathematical review |
| All gates pass | Submit to governance |
| No safe repair | Stop and escalate |

## Safety

The orchestrator never edits source, changes theorem assumptions, merges PRs, or promotes claims. Repair and repository write operations remain separate, explicitly authorized workflows. Do not place credentials in the TSV config or logs. Review commands before execution; the runner executes configured programs with the current user's permissions.


CI note: The orchestrator crate is tested by the repository CI job; use the latest pull-request head SHA when evaluating results.

The `plan` subcommand is informational and exits successfully; a pending assurance decision is not a command failure.
