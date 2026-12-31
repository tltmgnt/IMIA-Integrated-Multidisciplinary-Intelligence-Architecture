# M31 — Formal System-State Ontology and Transition Contract

## Purpose

M31 adds an explicit lifecycle state model to the existing Universal Eventuality
Execution Engine (UEEE). It reuses the existing 140-scenario matrix,
E001–E160 canonical catalog, ResearchEventStore, CampaignEvidenceRegistry, and
TECT-X authority. It does not create another event registry or evidence store.

The implementation is a bounded transition validator. It does not persist state,
authenticate guard evidence, schedule workers, or prove system-wide correctness.

## Lifecycle states

| State | Meaning |
|---|---|
| INTAKE | Request received; identity and scope not yet validated |
| INVESTIGATING | Repository, task, and evidence reconnaissance |
| DIAGNOSED | Root-cause hypotheses and supporting observations recorded |
| PLANNED | Repair plan and risk controls prepared |
| AUTHORIZATION_PENDING | Awaiting host authorization |
| EXECUTING | Authorized, isolated operation in progress |
| VERIFYING | Focused and full validation underway |
| REPRODUCING | Independent reproduction underway |
| EVIDENCE_REVIEW | Evidence and provenance under review |
| REVALIDATION | Stale, changed, or incomplete evidence must be regenerated |
| ACCEPTED | Evidence gates satisfied; no merge authority implied |
| HUMAN_APPROVAL | Explicit human decision required for consequential action |
| MERGED | Merge has occurred and must be separately verified |
| REJECTED | Proposed claim or result rejected |
| ESCALATED | Requires higher-authority or specialist review |
| BLOCKED | A mandatory precondition or assurance gate is unsatisfied |

## Allowed transitions

The Rust implementation is authoritative for the executable edge list in this
increment. The principal route is:

`INTAKE → INVESTIGATING → DIAGNOSED → PLANNED → AUTHORIZATION_PENDING
→ EXECUTING → VERIFYING → REPRODUCING → EVIDENCE_REVIEW
→ ACCEPTED → HUMAN_APPROVAL → MERGED`

Recovery routes are explicit: BLOCKED and ESCALATED may return to INVESTIGATING
after remediation; REJECTED may move only to REVALIDATION. Merged work cannot
silently return to an earlier lifecycle state.

## Mandatory transition guards

- Entering EXECUTING requires explicit host authorization.
- Entering VERIFYING, REPRODUCING, EVIDENCE_REVIEW, ACCEPTED, or MERGED
  requires evidence bound to the exact current source head.
- Entering REPRODUCING, EVIDENCE_REVIEW, or ACCEPTED requires complete
  mandatory evidence.
- Entering EVIDENCE_REVIEW or ACCEPTED requires successful independent
  reproduction.
- Entering MERGED requires explicit human approval and current-head evidence.

Guard booleans are assertions supplied by the caller. This function does not
authenticate the source of those assertions. A production integration must bind
them to verified authorization and evidence records.

## Invariants and non-claims

1. Illegal or skipped transitions are rejected.
2. Missing guards fail closed.
3. ACCEPTED is not equivalent to MERGED.
4. ACCEPTED does not itself authorize claim promotion.
5. Independent reproduction is an eligibility condition, not a TECT-X decision.
6. The transition validator is not a durable state store.
7. Unit tests establish only the behavior of the tested transition function.
8. No claim of exhaustive eventuality coverage or formal proof is made.

## Validation

Run from the repository root:

```bash
cargo test --manifest-path assurance/Cargo.toml
```

The transition tests cover illegal/skipped transitions, missing authorization,
stale-head/evidence gates, independent reproduction, human approval, and
recovery-route restrictions. Record the exact commit and actual command result
when executing validation; this document does not claim a test run.

## Roadmap

| Milestone | Deliverable | Status |
|---|---|---|
| M31.1 | Lifecycle state vocabulary and allowed edges | Implemented in this increment |
| M31.2 | Fail-closed transition guards | Implemented in this increment |
| M31.3 | Regression tests for guarded transitions | Added; CI validation pending |
| M31.4 | Durable state persistence and replay | Not implemented here |
| M31.5 | Authenticated evidence/authorization bindings | Not implemented here |
| M32 | Dependency and interface intelligence | Next |
| M33 | Eventuality interaction engine | Pending |

