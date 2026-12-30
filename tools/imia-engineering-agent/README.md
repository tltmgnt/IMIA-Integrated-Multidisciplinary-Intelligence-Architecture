# IMIA Ω Standalone Agentic Engineering & Verification Agent

A Rust-first, evidence-gated controller for repeatable repository engineering. The controller now connects to IMIA's existing canonical 160-event eventuality registry and provides durable task records, an append-only hash-chained task event log, commit-bound evidence records, and a TECT-X governance transition gate.

It does not create a competing event catalog, replace ResearchEventStore or CampaignEvidenceRegistry, bundle a model, acquire credentials, or claim correctness from a green command. The configured AI CLI is a reasoning adapter; it is not an independent verifier or approval authority.

## Requirements

- Rust toolchain (edition 2021)
- Git
- Optional: a local AI coding-agent CLI configured through `IMIA_REASONER_COMMAND`

## Build and test

From this directory:

```bash
cargo fmt --check
cargo test
cargo clippy --all-targets -- -D warnings
cargo build --release
```

## Core workflow

Run from the repository root, or pass the repository path after the command.

```bash
# Inspect repository identity, branch, HEAD, working tree, and diff hygiene
cargo run --manifest-path tools/imia-engineering-agent/Cargo.toml -- audit .

# Audit the authoritative 160-event registry and its six coverage dimensions
cargo run --manifest-path tools/imia-engineering-agent/Cargo.toml -- catalog-audit .

# Initialize an evidence-gated engineering task
cargo run --manifest-path tools/imia-engineering-agent/Cargo.toml -- init-task . r25-decoder "PR 1076 decoder assurance"

# Record evidence against the exact tested commit
cargo run --manifest-path tools/imia-engineering-agent/Cargo.toml -- record-evidence . r25-decoder baseline verification YOUR_40_CHARACTER_COMMIT_SHA ci://run/123 PASS

# Advance governance only when the evidence gate is satisfied
cargo run --manifest-path tools/imia-engineering-agent/Cargo.toml -- transition . r25-decoder UNDER_REVIEW "Scope and baseline recorded"
cargo run --manifest-path tools/imia-engineering-agent/Cargo.toml -- status . r25-decoder
```

Evidence kinds used by later gates:
- `verification`: required for VALIDATED.
- `independent_reproduction`: required for REPRODUCED and VALIDATED.
- `adversarial` and `recovery`: required for STABLE.
- `human_approval`: required for ASSURED.

A `SUPPORTED` transition requires at least one PASS evidence record bound to the current Git HEAD. Every later transition rechecks the relevant evidence against current HEAD. A commit change therefore makes old evidence insufficient for promotion.

## Connect an external reasoner

```bash
IMIA_REASONER_COMMAND="your-agent-cli --print" cargo run --manifest-path tools/imia-engineering-agent/Cargo.toml -- reason . "Inspect PR checks and propose a minimal evidence-backed diagnosis"
```

The command is split into an executable and arguments; it is not evaluated by a shell. Provider-specific authentication and flags remain the operator's responsibility.

## Durable task layout

Task records are created under `.imia/engineering-agent/tasks/<task-id>/`:
- `task.json`: initial task scope and starting commit.
- `events.jsonl`: append-only task, evidence, and governance events.
- Each event is linked to its predecessor with a SHA-256 digest; log reads verify sequence and hash-chain integrity.
- A process-level create-new lock prevents concurrent appends to the same task log.

These records are local working artifacts. They are not automatically committed, uploaded, or registered as scientific evidence.

## Safety and assurance boundaries

- Default behavior is inspect/propose/verify, not auto-commit.
- The controller does not merge, approve, close, force-push, publish releases, read secrets, or alter branch protection.
- The task log is tamper-evident, not authenticated or immutable against a privileged filesystem attacker.
- Evidence references are operator-supplied pointers; the controller does not fetch or independently validate their contents.
- Governance transitions enforce evidence categories and exact commit binding, but a recorded PASS is only as trustworthy as its underlying verifier and provenance.
- `ASSURED` requires explicit `human_approval` evidence bound to current HEAD. The current local controller records the approval reference but does not authenticate the approver or verify a signature; this is not an authorization security boundary.
- A catalog audit checks the canonical registry's identity, 160 ordered unique IDs, and coverage status vocabulary. It does not establish implementation coverage or catalog exhaustiveness.
- A model proposal is not an implementation, test result, proof, or approval.

See [the agentic engineering process](../../docs/AGENTIC_ENGINEERING_PROCESS.md) and [the architecture](../../docs/AGENTIC_ENGINEERING_AGENT_ARCHITECTURE.md).


## Verify artifact bytes before recording evidence

The controller includes a fail-closed local artifact byte verifier:

```bash
cargo run --manifest-path tools/imia-engineering-agent/Cargo.toml -- verify-artifact . artifacts/result.json EXPECTED_LOWERCASE_SHA256
```

The command resolves the artifact path, rejects parent traversal and symlink escapes outside the repository, streams the file through SHA-256, and returns a machine-readable `BYTES_VERIFIED` record only when the actual bytes match the expected digest. A mismatch exits nonzero.

This closes one narrow gap in artifact assurance: it verifies the bytes currently present at a repository-contained path. It does **not** authenticate the artifact producer, establish immutable storage, prove the artifact came from a particular workflow, authenticate operator identity, or establish scientific validity. Reverify immediately before consumption, and bind the resulting digest and exact commit to the evidence record. Do not interpret `BYTES_VERIFIED` as `REPRODUCED` or `ASSURED`.

## Dual-workstream assurance contracts

The `imia-independent-review` library now exposes `campaign` contracts for a shared supervisor coordinating multiple PR workstreams:

- Each workstream has an independent ID, PR number, state, and exact 40-character source SHA.
- Historical baselines must be marked merged and carry the actual 40-character GitHub merge commit SHA; active repair targets cannot be marked merged or carry a merge commit identity.
- Evidence is bound to exactly one workstream and its current pinned SHA.
- Gates may reference only evidence belonging to the same workstream.
- Required gates fail closed when evidence is missing, stale, pending, failed, or not established. A gate may set `required: false` to keep a separately scoped research obligation visible without blocking the finite engineering campaign; the non-PASS state is still retained.
- A TECT-X `Accept` decision is rejected unless that workstream's required gates pass.

The contracts are in `rust/independent_review/src/campaign.rs` and are exported as `imia_independent_review::campaign`. Unit tests cover cross-workstream evidence substitution, stale evidence, historical PR state, pending required evidence, independent workstream acceptance, and duplicate references.

The agent's `campaign-audit` command adapts the versioned campaign JSON manifest to these shared typed contracts:

```bash
cargo run --manifest-path tools/imia-engineering-agent/Cargo.toml -- campaign-audit . tools/imia-engineering-agent/campaigns/omega-dual-pr-1122-978.json
```

It returns `CAMPAIGN_BLOCKED` when a required gate or global gate is failed, pending, or not established, and rejects malformed or cross-workstream evidence references. The adapter now records actual merge commit identities for historical baselines and honors explicit optional research gates. **Limitations:** the CLI does not yet execute full JSON Schema validation, retrieve evidence artifacts, verify artifact digests, or authenticate evidence provenance; its current adapter derives typed evidence records from manifest gate fields. These are still Level A implementation gaps, not completed capabilities.

Example invocation of the crate test suite:

```bash
cargo test --manifest-path rust/independent_review/Cargo.toml --all-targets
cargo clippy --manifest-path rust/independent_review/Cargo.toml --all-targets -- -D warnings
```

These are contract-level invariants, not yet a durable concurrent scheduler. The module does not parse the campaign JSON file, create isolated worktrees, execute GitHub diagnostics, launch patch workers, authenticate evidence writers, or perform independent reproduction. Those remain explicit release gates.


## Specialized IDVN / IRRL PR repair agent

For autonomous, multi-role repair of IDVN / IRRL pull requests, use the
[IMIA IDVN PR Repair Orchestrator](../../.github/agents/imia-idvn-pr-repair.agent.md).
Its process and required evidence artifacts are documented in
[IDVN Agentic PR Repair Process](../../docs/IDVN_AGENTIC_PR_REPAIR_PROCESS.md).

The specialized profile coordinates a PR/CI investigator, implementation engineer,
independent adversarial reviewer, verification engineer, and TECT-X governance
controller. It requires exact-SHA evidence, regression tests, exact-head CI,
independent challenge, and a clean reproduction where available. It never merges,
approves, or promotes a scientific claim. The profile is an instruction set for a
compatible coding-agent runtime; it does not itself run continuously or provision
GitHub credentials.
