# IMIA Ω Standalone Agentic Engineering Agent — Architecture

## Architecture

The standalone controller is a small Rust executable with a narrow responsibility boundary:

- **Repository observer:** reads Git root, branch, HEAD, working-tree status, remotes, and diff hygiene.
- **Reasoning adapter:** passes a task and current audit context to an explicitly configured external agent CLI. No model vendor or credentials are bundled.
- **Policy gate:** rejects arbitrary commands and allows only reviewed verification command shapes.
- **Verification runner:** executes approved checks and reports raw outcomes.
- **Evidence reporter:** emits human-readable audit/verification reports. A future extension can serialize the same contract to the repository's canonical evidence registry.
- **Human governance:** retains approval over code publication and all consequential GitHub state changes.

## Agent roles (logical, not independent proof authorities)

1. **Coordinator:** maintains task scope, stage, and budget.
2. **Repository analyst:** maps source, tests, CI, schemas, and dependencies.
3. **Failure analyst:** reproduces and classifies failures.
4. **Repair planner:** compares hypotheses and proposes minimal changes.
5. **Implementation worker:** applies approved changes in a dedicated branch.
6. **Test engineer:** adds regression and adversarial cases.
7. **Formal verifier:** runs Lean and audits theorem assumptions.
8. **Independent verifier:** reproduces with a distinct path where feasible.
9. **Evidence curator:** records exact SHA, commands, artifacts, and limitations.
10. **Curriculum curator:** records transferable learning after evidence is complete.
11. **Governance controller:** blocks unsupported promotion and external actions.

These roles can be implemented by one or more model agents. Role separation does not imply independence; disclose shared models, prompts, tools, and code.

## Execution modes

- `audit`: read-only Git repository inspection.
- `verify`: runs built-in diff hygiene check.
- `run-check`: runs one exact allowlisted command shape.
- `reason`: delegates task planning to an operator-configured local AI-agent CLI, supplying audit context.

No mode merges, closes, approves, force-pushes, publishes releases, edits branch protection, or reads secrets.

## Planned extensions

1. Structured JSON evidence manifests and schema validation.
2. GitHub PR/check-run adapter with read-only default permissions.
3. Reproducible sandbox execution and per-command time/resource limits.
4. Rust patch worker with diff allowlist and mandatory human approval before commit.
5. Lean theorem/axiom inventory and independent certificate-checker integration.
6. Adversarial test orchestration and isolated reproduction worker.
7. Canonical curriculum and event-registry integration.
8. Human approval tokens for explicitly authorized GitHub write operations.

Extensions must preserve least privilege, exact commit binding, audit logs, and fail-closed behavior.
