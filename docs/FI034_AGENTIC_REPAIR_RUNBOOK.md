# FI-034 Agentic Repair and Verification Runbook

**Target:** PR #1172 — FI-034 local-state preflight before external monotonic-anchor advancement  
**Repository:** `tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture`  
**Governing method:** ResearchOS Ω / TGA-Ω / TECT-X  
**Authority:** Repair and verification only. Merge, approval, deployment, and publication remain outside this agent's authority.

## 1. Objective and safety contract

The agent repairs and verifies the ordering contract:

1. Validate the signed candidate snapshot and applicable trust/time/sequence constraints.
2. Read and validate the local policy head.
3. Confirm local state is the expected predecessor or the exact idempotent retry target.
4. Only then perform the external monotonic-anchor compare-and-swap.
5. Commit local state and reconcile the resulting heads under the existing transaction/recovery contract.

A divergent or rolled-back local store must not advance the external anchor to a successor that the local store cannot commit.

The key rejection invariant is:

[
	ext{LocalPreflightReject} Rightarrow
	ext{ExternalAnchorAfter}=	ext{ExternalAnchorBefore}
]

This runbook does not establish power-loss durability, privileged rollback resistance, multi-host consensus, or production attestation.

## 2. Agent team and separation of duties

| Role | Responsibility | Must not do |
|---|---|---|
| Orchestrator | Task lifecycle, checkpoints, dispatch, final synthesis | Self-certify |
| Observer | Live GitHub state, exact diff and logs | Infer from stale evidence |
| Diagnostician | Root cause and TGA-Ω gaps | Patch before baseline |
| Planner | Competing hypotheses and acceptance criteria | Hide unresolved assumptions |
| Implementer | Minimal code/test/doc repair | Weaken tests or protections |
| Verifier | Local and CI verification | Treat queued checks as passes |
| Independent reproducer | Clean checkout, separate process | Claim independence without evidence |
| TECT-X governor | Accept/reject/revalidate/escalate/block | Override missing evidence |
| Recorder | Immutable run receipt and provenance | Rewrite failed history |

If roles execute within one process or under one identity, record the limitation. A role label is not proof of independence.

## 3. State machine

```mermaid
flowchart TD
  A[Initialize task and identity] --> B[Observe live PR and exact head]
  B --> C[Capture baseline and current failures]
  C --> D[Diagnose root cause and TGA-Omega gaps]
  D --> E[Compare repair hypotheses]
  E --> F[Define acceptance criteria]
  F --> G{Authorized bounded change?}
  G -->|No| X[BLOCKED / ESCALATE]
  G -->|Yes| H[Implement minimal patch]
  H --> I[Local regression and lint]
  I --> J{Local checks pass?}
  J -->|No| D
  J -->|Yes| K[Exact-head CI verification]
  K --> L{All required checks complete and pass?}
  L -->|No| D
  L -->|Yes| M[Independent clean-checkout reproduction]
  M --> N{Evidence independent and sufficient?}
  N -->|No| O[REVALIDATE / BLOCKED]
  N -->|Yes| P[TECT-X governance]
  P --> Q{Decision}
  Q -->|ACCEPT| R[Record accepted dossier]
  Q -->|REJECT| S[Record rejection and stop]
  Q -->|ESCALATE| T[Human review]
  Q -->|REVALIDATE| D
  Q -->|BLOCKED| X
```

## 4. Eventuality coverage

| Event | Detection | Required handling | Acceptance evidence |
|---|---|---|---|
| Valid first acceptance | Local and external genesis | Accept once | Both heads advance consistently |
| Valid successor | Local head equals predecessor | Accept successor | Expected sequence and digest |
| Exact retry | Local head equals retry target | Idempotent success | No duplicate mutation |
| Local rollback | Local head older than external anchor | Reject before anchor CAS | External head unchanged |
| Local DB deleted | Missing local head with non-genesis anchor | Reject | External head unchanged |
| Local divergence | Neither predecessor nor retry target | Reject | External head unchanged |
| Concurrent local write | Version/head changes during operation | Revalidate/abort safely | No unaccounted advancement |
| Concurrent anchor write | CAS conflict | Re-read and revalidate | No blind overwrite |
| Invalid signature | Cryptographic validation fails | Reject before mutation | Anchor unchanged |
| Wrong root / revoked key | Trust policy fails | Reject before mutation | Anchor unchanged |
| Expired/not-yet-valid snapshot | Time policy fails | Reject before mutation | Anchor unchanged |
| Retry after partial commit | Recovery state ambiguous | Reconcile or block | Durable transaction evidence |
| CI runs old SHA | SHA mismatch | Discard as acceptance evidence | Final-head run |
| Workflow not triggered | Missing run | Repair path filters or trigger | Focused run exists |
| Lint failure | Ruff log | Fix ordering/style without suppression | Ruff success |
| Independent reproduction absent | No clean-checkout receipt | Do not accept | Reproduction dossier |

## 5. ResearchOS Ω diagnosis

Use the five gap classes:

- (G_s), structural: ordering, typed state, invariants, transaction boundaries.
- (G_c), connectivity: local database and external anchor interaction, worker/verifier communication.
- (G_d), dynamic: retries, concurrency, crashes, rollback and recovery.
- (G_k), knowledge: exact-head evidence, provenance, reproducibility, uncertainty.
- (G_e), environmental: filesystem/database assumptions, runner environment, permissions, external services.

For each suspected defect, record:
- observation;
- hypothesis;
- supporting evidence;
- counterevidence;
- discriminating experiment;
- selected repair;
- residual risk.

Do not assign a numeric TGA-Ω score without an explicit measurement rubric and evidence.

## 6. Execution protocol

### Gate A — Live observation

Capture PR number, URL, base/head SHA, branch, state, mergeability, draft status, changed files, and all checks. Read the full implementation, test, docs, and workflow files at the observed SHA.

### Gate B — Baseline and diagnosis

Reproduce the reported failure before changing code. Record local and external anchor heads, snapshot identity, expected predecessor, exception, and whether external state changed.

### Gate C — Repair

Make only the smallest change that enforces preflight-before-CAS and preserves:
- valid genesis acceptance;
- valid successor acceptance;
- exact retry idempotency;
- rejection of divergent local state;
- unchanged external anchor after rejection;
- existing cryptographic, authorization, revocation, and time checks.

Add tests that would fail if the external anchor were advanced before local preflight. Avoid tests that merely assert an error without asserting unchanged external state.

### Gate D — Local verification

Run commands appropriate to the repository configuration. The expected focused workflow command is:

```bash
python -m pytest \
  tests/test_fi034_local_state_preflight.py \
  tests/test_fi033_real_anchor_process_crash_recovery.py \
  tests/test_fi032_real_anchor_retry_recovery.py \
  tests/test_fi031_anchor_crash_recovery.py \
  tests/test_fi030_nway_anchor_contention.py \
  tests/test_fi029_concurrent_anchor_initialization.py \
  tests/test_fi028_independent_process_reproduction.py \
  tests/test_fi025_hosted_monotonic_anchor.py \
  tests/test_fi024_approval_policy_anchor.py -q

python -m ruff check \
  src/imia/approval_policy_anchor.py \
  tests/test_fi034_local_state_preflight.py \
  tests/test_fi033_real_anchor_process_crash_recovery.py \
  tests/test_fi032_real_anchor_retry_recovery.py \
  tests/test_fi031_anchor_crash_recovery.py \
  tests/test_fi030_nway_anchor_contention.py \
  tests/test_fi029_concurrent_anchor_initialization.py \
  tests/test_fi028_independent_process_reproduction.py \
  tests/test_fi025_hosted_monotonic_anchor.py \
  tests/test_fi024_approval_policy_anchor.py
```

Record exact commands, environment, counts, and exit codes. Never convert a failure into a pass by suppressing the relevant test or lint rule.

### Gate E — Workflow verification

- Confirm the workflow triggers for all source/test/docs/workflow paths it executes.
- Capture workflow ID, run ID, job ID, event, head SHA, merge SHA, status, conclusion, and failed-step logs.
- Poll queued/running jobs until completed or explicitly record them as pending.
- A green run on an earlier commit is stale evidence.
- Review every required check; do not infer all-check success from the focused workflow alone.

### Gate F — Independent reproduction

Use a clean checkout at the exact final head. Reproduce:
1. valid first acceptance;
2. valid successor acceptance;
3. exact retry;
4. divergent or rolled-back local state rejection;
5. external anchor unchanged after rejection.

Use a separate process and record whether the implementation is independently written or merely re-executed. Process separation alone does not establish independent implementation.

### Gate G — TECT-X decision

| Decision | Required condition |
|---|---|
| ACCEPT | All required exact-head checks and reproduction evidence pass; no unresolved contradiction |
| REJECT | Reproducible safety violation or invalid evidence |
| REVALIDATE | Repair committed but checks/reproduction are pending or stale |
| ESCALATE | Evidence conflict or human judgment required |
| BLOCKED | Required authority, infrastructure, or evidence unavailable |

No merge action is performed by this agent. A separate human-approved workflow must handle any later merge.

## 7. Evidence receipt

Every run must emit a record equivalent to:

```json
{
  "task_id": "FI-034-PR-1172",
  "repository": "tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture",
  "pull_request": 1172,
  "base_sha": "<observed-base-sha>",
  "head_sha": "<exact-tested-head-sha>",
  "baseline": {
    "local_head": "<sequence-and-digest>",
    "external_anchor_head": "<sequence-and-digest>"
  },
  "root_cause": "<evidence-supported-cause>",
  "repair_commits": [],
  "changed_files": [],
  "tests": [],
  "workflow_runs": [],
  "independent_reproduction": {
    "performed": false,
    "process_independent": false,
    "implementation_independent": false,
    "limitations": []
  },
  "contradictions": [],
  "missing_evidence": [],
  "assurance_boundary": [
    "same-host SQLite integration only unless broader evidence is supplied"
  ],
  "tect_x_decision": "REVALIDATE"
}
```

Replace placeholders only with observed evidence. Preserve failed and superseded run receipts.

## 8. Stop conditions

Immediately stop the relevant action and preserve evidence if:
- repository or branch identity changes unexpectedly;
- exact head changes during diagnosis or verification;
- the local preflight cannot be shown to precede external mutation;
- a rejection mutates the external anchor;
- a test or security control is weakened to obtain a pass;
- a worker identity or evidence signature is invalid;
- required CI or independent reproduction evidence is unavailable;
- requested action exceeds the agent's authorization.

## 9. Completion criteria

FI-034 is repair-complete only when:
1. The ordering invariant is implemented and covered by a discriminating regression test.
2. Valid acceptance and exact retry remain correct.
3. Divergent local state is rejected with unchanged external anchor.
4. Focused tests and lint pass on the final exact head.
5. All required PR checks are complete and pass on the final exact head/merge ref.
6. Independent reproduction is documented with honest independence boundaries.
7. The run receipt is complete and TECT-X accepts the evidence.

Until then, report **REVALIDATE** or **BLOCKED**, not complete.
