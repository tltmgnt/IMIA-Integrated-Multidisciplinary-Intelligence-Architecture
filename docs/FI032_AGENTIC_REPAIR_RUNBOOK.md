# FI-032 Agentic Repair Runbook

**Target:** PR #1170 — FI-032 real-anchor exact-retry recovery  
**Agent profile:** `.github/agents/fi032-anchor-recovery.agent.md`  
**Execution model:** bounded, multi-role, evidence-gated agentic workflow  
**Governance:** ResearchOS Ω / TGA-Ω / TECT-X

## Objective

Use an agentic engineering process to diagnose, repair, verify, and preserve the exact-retry recovery implementation using the real SQLite host-anchor adapter. The agent is not authorized to merge the PR.

## Architecture

```mermaid
flowchart TD
    A[Human task authorization] --> B[Orchestrator]
    B --> C[Repository observer]
    C --> D[TGA-Ω diagnostician]
    D --> E[Repair planner]
    E --> F{Scope and head authorized?}
    F -- No --> X[BLOCKED / ESCALATE]
    F -- Yes --> G[Isolated implementer]
    G --> H[Focused tests and lint]
    H --> I{Local gates pass?}
    I -- No --> D
    I -- Yes --> J[Exact-head CI verifier]
    J --> K[Independent clean-checkout reproducer]
    K --> L[TECT-X evidence governor]
    L --> M{Evidence complete?}
    M -- No --> X
    M -- Yes --> N[Human review handoff]
    N --> O[Preserve run receipt]
```

The roles are logical responsibilities. They may be implemented as separate agents or as isolated sequential passes. A single agent must not self-certify independent reproduction.

## Process and gate outputs

| Phase | Required artifact | Gate |
|---|---|---|
| Initialize | Target snapshot, run ID, exact head | PR open, unmerged, expected branch |
| Observe | Diff, workflow/job/log inventory | Actual evidence retrieved |
| Diagnose | TGA-Ω causal report and alternatives | Root cause supported by logs/source |
| Plan | Minimal patch, regression test, rollback | Scope/head authorized |
| Repair | Changed paths, patch digest, commit | No unrelated or weakened checks |
| Local verify | Focused tests, Ruff, full relevant suite | All required commands exit 0 |
| CI verify | Exact-head workflow receipts | Every required job/step complete and successful |
| Independent reproduce | Clean-checkout receipt | Separate worker reproduces |
| Govern | TECT-X decision | ACCEPT or explicit BLOCKED/ESCALATE |
| Handoff | Human review report | No agent merge |

## FI-032 behavioral contract

The test harness must observe both independent state stores:

1. Start with external anchor and local policy state at predecessor sequence 0.
2. Verify the signed sequence-1 snapshot.
3. Advance the external anchor to the exact target.
4. Inject one interruption before local commit.
5. Confirm external target and unchanged local predecessor.
6. Retry the exact same signed snapshot.
7. Confirm local commit reaches target while external anchor remains at target.
8. Confirm repeated exact retry is idempotent and does not advance the anchor again.
9. Confirm divergent head or substituted snapshot fails closed.

The expected shape of state-reader outputs must match the real API contract, including optional/null metadata fields such as `updated_at` when returned. Prefer explicit field assertions or a canonical expected object rather than brittle partial dict equality.

## Failure and recovery policy

- One failure → diagnose from full log; no speculative patch.
- Same failure after repair → stop and reassess the root cause.
- Different failure → create a separate diagnosis; do not conflate it with the original.
- Stale head → invalidate old receipts and re-observe.
- Unknown workflow/job state → BLOCKED.
- Independent reproduction unavailable → NOT ESTABLISHED.
- Security/threat-model uncertainty → ESCALATE.
- No merge or approval without explicit human authorization.

## TGA-Ω gap register

Track five topological gap classes across the eight diagnostic dimensions:

- **Gs (structural):** missing or malformed state, test, schema, or workflow components.
- **Gc (connectivity/relational):** inconsistent contracts between anchor, local state, retry path, and evidence.
- **Gd (dynamic/functional):** incorrect state transitions, idempotency, or failure recovery.
- **Gk (knowledge/epistemic):** unsupported claims, missing logs, stale evidence, or unknown provenance.
- **Ge (environmental/dependency):** runtime, package, filesystem, process, or workflow environment mismatch.

Each gap entry must include evidence, severity, owner, proposed action, verification, and residual risk. Do not collapse a gap to zero merely because a test was added.

## Run receipt

Use the fields below for every execution:

```json
{
  "schema_version": "1.0",
  "run_id": "required-unique-id",
  "repository": "tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture",
  "pull_request": 1170,
  "base_sha": "40-character-sha",
  "observed_head_sha": "40-character-sha",
  "candidate_sha": "40-character-sha",
  "phases": [],
  "diagnoses": [],
  "repair_commits": [],
  "changed_paths": [],
  "verification": [],
  "independent_reproduction": {
    "status": "NOT_ESTABLISHED"
  },
  "tect_x_decision": "BLOCKED",
  "unresolved_gaps": [],
  "assurance_boundary": [
    "SQLite integration only",
    "No production anti-rollback claim",
    "No formal proof claim"
  ]
}
```

The example values are schema placeholders, not evidence.

## Completion criteria

The agentic process is complete only when all mandatory gates are supported by exact-head receipts and the final report identifies remaining limits. A passing test suite alone does not establish production security, theorem correctness, or scientific truth.
