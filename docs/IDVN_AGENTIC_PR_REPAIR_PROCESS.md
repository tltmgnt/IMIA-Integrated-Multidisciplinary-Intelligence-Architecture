# Agentic PR Repair Process — IDVN / IRRL

## Purpose

Provide a repeatable, autonomous-but-governed process for diagnosing and repairing PR #1184. The agent coordinates investigation, implementation, adversarial review, verification, and governance rather than allowing one model response to both propose and certify a fix.

**Target:** [PR #1184](https://github.com/tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture/pull/1184)

## Agent topology

```mermaid
flowchart TD
    U[User task / PR target] --> S[Supervisor and baseline pinning]
    S --> I[PR and CI investigator]
    S --> E[IRRL / IDVN implementation engineer]
    S --> A[Independent adversarial reviewer]
    I --> L[Failure ledger]
    E --> P[Minimal patch + regression tests]
    A --> F[Findings and falsification attempts]
    L --> G[Verification engineer]
    P --> G
    F --> T[TECT-X governance controller]
    G --> T
    T -->|BLOCKED / UNKNOWN| S
    T -->|TESTED / VERIFIED| R[Repair dossier + PR update]
    R --> H[Human review / authorization]
```

Roles may run in parallel only after the supervisor pins the same immutable baseline SHA. The adversarial reviewer must independently derive expected behavior and cannot simply approve the implementation engineer's narrative. If subagents are unavailable, the supervisor executes each role in a separate pass and records role-specific evidence.

## State machine

```mermaid
stateDiagram-v2
    [*] --> BaselinePinned
    BaselinePinned --> Diagnosed
    Diagnosed --> Implemented
    Implemented --> LocalTested
    LocalTested --> AdversarialReview
    AdversarialReview --> ExactHeadCI
    AdversarialReview --> Blocked: material finding
    ExactHeadCI --> RepairLoop: failure
    RepairLoop --> Diagnosed
    ExactHeadCI --> Pending: queued / running
    Pending --> ExactHeadCI: new evidence
    ExactHeadCI --> Verified: required checks pass
    Verified --> IndependentReproduction
    IndependentReproduction --> IndependentlyReproduced: clean exact-SHA reproduction passes
    IndependentReproduction --> Blocked: reproduction fails
    IndependentlyReproduced --> HumanReview
    HumanReview --> [*]
```

No state may be skipped. A source edit does not imply a test pass; local tests do not imply exact-head CI; CI does not imply independent reproduction; and none of these implies scientific truth or formal proof validity.

## Execution phases and required artifacts

| Phase | Owner | Required artifact / exit condition |
|---|---|---|
| 0. Baseline | Supervisor + CI investigator | Exact PR/base/head SHA, diff, ancestry, checks, job logs |
| 1. Branch reconciliation | Implementation engineer | Non-destructive main integration and conflict audit |
| 2. Diagnosis | CI investigator + implementation engineer | Failure ledger with root cause and evidence |
| 3. Patch | Implementation engineer | Minimal patch plus regression tests |
| 4. Local verification | Verification engineer | Exact commands, exit codes, outputs, environment |
| 5. Adversarial challenge | Independent reviewer | Findings across data binding, actor separation, journal, signatures, trust, replay, promotion |
| 6. Exact-head CI | Verification engineer | All required workflow/job results bound to final head SHA |
| 7. Independent reproduction | Independent verifier | Clean environment and same-SHA reproduction record |
| 8. TECT-X disposition | Governance controller | Evidence-backed state and residual risk |
| 9. PR update | Supervisor | Dossier, concise PR body, no unsupported completion claim |

## Repair dossier schema

Each run should record:
- task ID, PR number, repository, UTC timestamp;
- base SHA, initial head SHA, final head SHA, merge-base SHA;
- workflow run IDs, job IDs, job conclusions, and log references;
- failure signature, source path/function, exact command, observed output;
- classification: code defect / fixture defect / regression / stale base / dependency / infrastructure / unknown;
- root cause and confidence;
- rejected repair hypotheses;
- changed paths and commit SHAs;
- regression tests and exact results;
- adversarial cases and findings;
- clean reproduction environment and exact SHA;
- TECT-X state, blockers, and next action.

## Safety gates

1. Never force-push, rewrite branch history, merge, approve, close, or enable auto-merge.
2. Never weaken validation, signatures, schemas, evidence checks, or tests to obtain green CI.
3. Never interpret queued jobs or zero-job failures as passing.
4. Never report success from a different SHA than the one under review.
5. Keep external reproduction, formal proof review, scientific falsification, and claim acceptance as distinct evidence lanes.
6. Keep theorem verification and claim promotion false unless their independent domain-specific authorities explicitly establish them.
7. Human review remains the final governance gate for consequential repository actions.

## How to invoke

Open the repository in an agent-enabled coding environment and select **IMIA IDVN PR Repair Orchestrator** from `.github/agents/imia-idvn-pr-repair.agent.md`. Give it the PR URL or say:

> Repair PR #1184 end-to-end using the IMIA IDVN PR Repair Orchestrator. Inspect live PR and CI, synchronize safely with current main, reproduce and diagnose every failure, implement minimal fixes and regression tests, run local and exact-head CI, conduct an independent adversarial review, and update the repair dossier and PR description. Do not merge. Stop and report any unresolved blocker.

The profile supplies the operating contract. The connected coding-agent environment supplies actual repository checkout, terminal, and GitHub permissions. A profile file alone does not run in the background or grant credentials.

## Current known state at authoring

PR #1184's previous observed head was `08d7cdef245d87bdff3449bc3129b5b47c40ed0c`. A fixture correction was committed, but exact-head full-suite verification had not been observed. The current main has since advanced to include additional CNF event-handler work. The agent must re-fetch both PR and main before acting; this historical note is not a live status assertion.
