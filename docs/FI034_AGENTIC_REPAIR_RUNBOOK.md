

## 10. Executable controller integration

FI-034 uses the existing Rust standalone engineering controller at `tools/imia-engineering-agent`. This is the durable local task/evidence/governance layer; the Markdown agent profile defines role responsibilities and does not itself spawn multiple independent model agents.

### Runtime verification

The focused FI-034 GitHub Actions workflow has a separate `agent-runtime` job. It runs these commands from `tools/imia-engineering-agent` on the same candidate commit:

```bash
cargo fmt --check
cargo test
cargo clippy --all-targets -- -D warnings
```

The job is required as part of the focused workflow. A pass validates the configured Rust controller checks, not the entire agentic system or the FI-034 safety contract by itself.

### Task journal usage

Initialize a durable task record from the repository root:

```bash
cargo run --manifest-path tools/imia-engineering-agent/Cargo.toml -- init-task . FI034-PR-1172 "FI-034 local-state preflight repair and verification"
```

Use the existing controller commands:

- `audit` — capture Git repository state.
- `status` — validate and summarize the task journal.
- `record-evidence` — append evidence metadata bound to a commit SHA.
- `transition` — request a TECT-X state transition subject to the executable evidence gates.

Record workflow run/job IDs and log/artifact references, not only a prose assertion that a check passed. Record failed and superseded evidence rather than overwriting it. Do not mark queued, skipped, missing, cancelled, stale, or failed checks as PASS.

### Explicit current limitations

- The current controller supports logical role separation but does not yet dispatch a fleet of isolated independent model workers.
- The reasoning adapter invokes one operator-configured external agent CLI; it does not provide separate model identities or independent implementation by itself.
- Evidence records are hash-chained metadata and references. The controller does not independently authenticate GitHub workflow identities or prove that a referenced artifact was produced by a trusted worker.
- The current command allowlist is intentionally narrow; do not bypass it with shell wrappers or arbitrary command strings.
- Durable local journal semantics do not imply distributed consensus, immutable storage against privileged attackers, or exactly-once external effects.

These limitations are hard gates, not wording details. E3 isolated multi-agent dispatch and E4 authenticated evidence provenance remain open engineering increments until implemented and tested.

## 11. Updated completion gate

The FI-034 agentic integration is eligible for a positive runtime assessment only after both the `local-state-preflight` and `agent-runtime` jobs pass at the final exact head, the complete required PR check set is green, and the clean-checkout reproduction is recorded. The agent-platform 10/10 designation additionally requires implementation and independent evidence for isolated worker dispatch, authenticated provenance, bounded execution/recovery, and adversarial benchmark coverage. FI-034's focused workflow alone cannot award that designation.

 
## 12. Agentic execution specification

The normative execution protocol, logical role contracts, TECT-X state machine, evidence schema, FI-S01–FI-S48 register, adversarial test requirements, and stop conditions are maintained in [FI034_AGENTIC_REPAIR_CONTROLLER_SPEC.md](FI034_AGENTIC_REPAIR_CONTROLLER_SPEC.md). Keep this runbook operationally aligned with that specification.

The 48 scenarios are specified coverage, not executed evidence. Record each executed scenario separately against the exact tested commit SHA. Any new commit invalidates earlier exact-head test and CI evidence.

## 13. Executable scenario registry

The FI-034 scenario register is now machine-readable at `docs/FI034_AGENTIC_SCENARIO_REGISTRY.json`. The focused workflow's `scenario-registry` job runs the validator and its regression tests. Candidate file mappings are not scenario-level proof; unmapped scenarios remain explicit, and no scenario is marked executed without evidence. See the controller specification for the coverage semantics and remaining gates.
