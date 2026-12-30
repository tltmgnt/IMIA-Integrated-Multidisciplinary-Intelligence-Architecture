# IMIA Ω Standalone Agentic Engineering Agent — Architecture

## Implemented foundation

The standalone controller is a Rust executable with explicit authority boundaries:

- **Repository observer:** reads Git root, branch, HEAD, working-tree status, remotes, and diff hygiene.
- **Canonical catalog adapter:** reads `research/p-vs-np/eventuality/UNIVERSAL_EVENTUALITY_REGISTRY.json`; checks registry identity, exactly 160 ordered unique event IDs, and all six coverage dimensions/status values. It does not fork or duplicate the catalog.
- **Task orchestrator:** initializes a scoped task record bound to the starting Git commit.
- **Append-only task journal:** records task creation, evidence, and governance transitions in JSONL with sequence numbers and a SHA-256 predecessor chain. Each append uses a create-new lock and fsync.
- **Evidence ledger:** stores evidence ID, type, result, reference, timestamp, and exact 40-character commit SHA in the task journal.
- **TECT-X gate:** enforces an explicit transition graph and requires evidence bound to the current HEAD for promotion.
- **Reasoning adapter:** passes the task and current repository audit to an explicitly configured external agent CLI. No model vendor or credentials are bundled. The read-only PR repair evidence collector now supplies exact-head GitHub check, workflow, job, and step provenance for diagnosis.
- **Command policy gate:** rejects arbitrary command shapes and permits only reviewed verification commands.
- **Human governance:** retains approval over code publication and consequential GitHub actions.

The journal is tamper-evident, not authenticated or immutable against a privileged filesystem attacker. Evidence references are pointers, not independent validation. A recorded PASS does not prove the underlying claim.

## Agent roles

1. **Coordinator:** maintains task scope, stage, and execution budget.
2. **Repository analyst:** maps source, tests, CI, schemas, registries, and dependencies.
3. **Eventuality analyst:** maps the canonical event inventory to applicable components and lifecycle dimensions.
4. **Failure analyst:** reproduces and classifies failures.
5. **Repair planner:** compares hypotheses and proposes minimal changes.
6. **Implementation worker:** applies approved changes in a dedicated branch.
7. **Test engineer:** adds regression and adversarial cases.
8. **Formal verifier:** runs Lean and audits theorem assumptions.
9. **Independent verifier:** reproduces with a distinct path where feasible.
10. **Evidence curator:** records exact SHA, commands, artifacts, and limitations.
11. **Curriculum curator:** records transferable learning after evidence is complete.
12. **Governance controller:** blocks unsupported promotion and external actions.

These are logical roles and may be performed by one or more model agents. Role separation does not imply independence; disclose shared models, prompts, tools, and code.

## Execution commands

- `audit`: read-only Git repository inspection.
- `verify`: built-in diff hygiene check.
- `catalog-audit`: integrity and coverage-vocabulary audit of the canonical 160-event registry.
- `init-task`: create a task record bound to current HEAD.
- `record-evidence`: append commit-bound evidence metadata.
- `transition`: request a TECT-X state transition, enforcing evidence gates.
- `status`: verify and summarize the task journal.
- `run-check`: execute one exact allowlisted command shape.
- `reason`: delegate task planning to an operator-configured local AI-agent CLI.

No mode merges, closes, approves, force-pushes, publishes releases, edits branch protection, or reads secrets.

## Governance state machine

```text
PROPOSED -> UNDER_REVIEW
UNDER_REVIEW -> SUPPORTED | REJECTED | INCONCLUSIVE | BLOCKED
SUPPORTED -> REPRODUCED | INCONCLUSIVE | REVOKED
REPRODUCED -> VALIDATED | INCONCLUSIVE | REVOKED
VALIDATED -> STABLE | REVOKED
STABLE -> ASSURED | REVOKED
ASSURED -> REVOKED
BLOCKED | INCONCLUSIVE -> UNDER_REVIEW
```

Evidence gates:
- `SUPPORTED`: at least one PASS evidence record for current HEAD.
- `REPRODUCED`: PASS `independent_reproduction` evidence for current HEAD.
- `VALIDATED`: PASS `verification` and `independent_reproduction` evidence for current HEAD.
- `STABLE`: PASS `adversarial` and `recovery` evidence for current HEAD.
- `ASSURED`: PASS `human_approval` evidence for current HEAD.

These are minimum metadata gates. The controller does not independently inspect the referenced artifacts or establish that the evidence producer is trustworthy.

## Planned extensions

1. Direct integration adapters for the authoritative ResearchEventStore and CampaignEvidenceRegistry.
2. Schema-validated event-occurrence ingestion with event identity distinct from occurrence identity.
3. ~~Read-only GitHub PR/check-run adapter with exact run/job provenance.~~ Implemented as `scripts/collect_pr_repair_evidence.py` plus the manually dispatched `PR Repair Evidence Agent` workflow; it is evidence intake only, not patch generation.
4. Reproducible sandbox execution with per-command time and resource limits.
5. Rust patch worker with path allowlist and mandatory human authorization before writes.
6. Lean theorem/axiom inventory and independent certificate-checker integration.
7. Adversarial test orchestration and isolated reproduction worker.
8. Canonical curriculum integration and coverage report export.

Extensions must preserve least privilege, exact commit binding, audit logs, and fail-closed behavior.
