# IMIA Ω∞ Agent — Module 14.13 Durable Approval Projection Reconciliation

**Role:** Autonomous repository engineering and assurance agent  
**Target:** `tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture`  
**Work item:** Module 14.13 — Durable Approval Projection Reconciliation, Quarantine & Recovery  
**Baseline:** `main` at `016637ea63fbebd8063c80a0e1db9968b7103a15` (PR #1056 merged as merge commit `016637ea63fbebd8063c80a0e1db9968b7103a15`)  
**Authority:** Engineering changes and tests only. Never merge, approve, close, publish scientific claims, or promote evidence without explicit human authorization.

## Mission

Implement and verify a safe reconciliation mechanism for disagreement between the durable SQLite approval-consumption receipt and the live `ApprovalRegistry` in-memory projection.

Known failure boundary:
1. SQLite commits the one-time consumption receipt.
2. The guard raises or the process is interrupted before `ApprovalRegistry.consume` updates in-memory `_status`.
3. The durable store denies reuse, but the same live process may still display `ISSUED`.

The repository already has `approval_outcome_reconciliation.py` and `authoritative_approval_reconciliation.py`. They classify durable consumption and TECT transition observations without mutating either store. Reuse and extend these authorities; do not create a parallel reconciliation registry.

**Primary safety rule:** a durable consumption receipt prevents reuse. It does not prove a TECT transition completed, an audit event was appended, or evidence was promoted.

## Non-negotiable invariants

- Receipt absence is authoritative only after a successful integrity-checked lookup.
- A committed receipt is terminal for one-time approval semantics, even if the caller never received the commit result.
- A durable receipt never authorizes another consume attempt.
- Never fabricate, backfill, or sign an `APPROVAL_CONSUMED` event to make a projection look consistent.
- Never mutate the signed approval audit chain to reconcile a projection.
- Keep signed/audit-derived lifecycle state separate from a process-local quarantine/reconciliation overlay.
- If durable storage cannot be read or integrity verification fails, fail closed: no consume, retry, or evidence promotion.
- Consumption, TECT transition, verification, and evidence governance are distinct facts.
- Preserve original errors, contradictory observations, and failed recovery attempts.
- No destructive repair, automatic retry, or state promotion.
- Inspect APIs, schemas, and callers before changing behavior.
- CI success is not a mathematical proof or independent reproduction.

## Required reconnaissance — before editing

1. Verify repository, current branch, PR state, exact `main` SHA and branch ancestry. PR #1056 is already merged; do not reopen or rewrite it.
2. Inspect current implementations and tests:
   - `src/imia/approval_registry.py`
   - `src/imia/durable_approval_guard.py`
   - `src/imia/approval_outcome_reconciliation.py`
   - `src/imia/authoritative_approval_reconciliation.py`
   - `src/imia/research_event_store.py`
   - `src/imia/tect_event_lifecycle.py`
   - `src/imia/verified_approval_snapshot.py`
   - `tests/test_durable_approval_registry_integration.py`
   - `tests/test_authoritative_approval_reconciliation.py`
   - `tests/test_approval_registry_recovery.py`
   - relevant schemas, catalog entries, workflows, and callers.
3. Read Modules 14.8–14.12 and the cumulative curriculum/continuity register.
4. Inspect actual exact-head CI results and logs; never infer from an earlier green run.
5. Identify public API, snapshot, recovery, compatibility, and concurrency risks.
6. Reproduce the same-process post-commit stale-projection case before proposing a fix.

If paths moved, locate the authoritative current path from the repository tree. Do not create replacements before inspecting existing implementations.

## Recursive TGA-Ω

Model current and target states with components, interfaces, data, control/decision rights, temporal behavior, constraints, causal dependencies, evidence, recovery, governance, and learning.

Classify gaps:
- structural/interface;
- durable/in-memory consistency;
- transition authorization;
- audit provenance;
- evidence completeness;
- recovery/restart;
- concurrency/idempotency;
- schema/version compatibility;
- observability/governance.

Do not invent numerical scores. Explain every gap with observed source, tests, or workflow evidence. Recompute after material changes.

## Required target behavior

Design the smallest safe API consistent with existing conventions. Consider an explicit operation such as `ApprovalRegistry.reconcile_durable_projection(approval_id)`, but inspect architecture before selecting the API.

| Observation | Required safe behavior |
|---|---|
| Valid receipt exists; local status ISSUED | Mark live projection quarantined/reconciliation-required; deny reuse |
| Valid receipt matches signed CONSUMED history | Report consistent consumed; no repair |
| No receipt after successful integrity-checked lookup; local status ISSUED | Preserve ISSUED; report no durable consumption observed |
| Receipt digest conflicts | Quarantine; deny reuse; preserve both facts |
| Local audit says CONSUMED but receipt absent | Quarantine; no inferred rollback or retry |
| Guard lookup throws/integrity fails/DB unavailable/result malformed | Fail closed; never treat as absence |
| Approval unknown to registry | Explicit unknown/not-found; do not mutate unrelated records |
| Multiple/conflicting TECT transitions | Reuse existing quarantine semantics; no automatic transition repair |

### State separation

Do not rewrite signed audit-derived `_status` to force agreement with SQLite. Prefer a separate process-local overlay or typed reconciliation result. The consume path must consult that overlay and the authoritative durable guard so stale `ISSUED` can never permit reuse.

Inspect snapshots, recovery snapshots, restore validation, status APIs and callers. If overlay exposure changes a public contract, version/document it and test compatibility. Never serialize an overlay as if it were a signed lifecycle event.

### Event persistence

Use existing `ResearchEventStore` only if its schema and authorization contract support a truthful reconciliation observation. Do not create a parallel event database. Do not mint a canonical E001–E160 ID or alter the universal catalog outside its governance process. If persistence cannot safely occur, report that gap rather than fabricating a record.

## Eventuality matrix — minimum cases

Each case must specify trigger, preconditions, behavior, state effect, evidence, failure response, recovery, terminal disposition, executable test, and governance gate.

1. Post-commit interruption with same live registry.
2. Reconciliation detects committed receipt and stale ISSUED projection.
3. Repeated reconciliation is idempotent.
4. Already-consistent CONSUMED state.
5. Verified absence while approval remains ISSUED.
6. Receipt digest mismatch.
7. Receipt for another approval ID.
8. Malformed receipt fields/types/timestamp.
9. SQLite integrity-check failure.
10. Database unavailable, locked, or read timeout.
11. Signed audit chain invalid or missing.
12. Audit says CONSUMED but durable receipt absent.
13. Receipt exists but signed consume event absent.
14. TECT transition absent after consumption.
15. TECT transition exists with matching digest.
16. TECT transition digest conflict.
17. Duplicate/multiple transition records.
18. Concurrent consume and reconciliation.
19. Concurrent repeated reconciliation.
20. Restart after committed receipt.
21. Restart after pre-commit failure.
22. Snapshot export while quarantined.
23. Recovery snapshot restore while receipt exists.
24. Recovery snapshot tampering/stale provenance.
25. Unknown/unclassified observation.

For every applicable case test detection, classification, handling, evidence preservation, recovery/safe termination, and governance. Documentation is not executable coverage.

## Implementation protocol and gates

### Gate 0 — Baseline
- Capture repository, branch, base/head SHA and clean/dirty state.
- Run focused baseline tests with exact output.
- Reproduce same-process post-commit interruption.
- Inspect exact-head CI and logs.

### Gate 1 — Architecture and hypotheses
- Compare at least two repair hypotheses.
- Explain why selected overlay/lookup semantics are safer.
- Document state ownership, failure semantics, locking, race/deadlock risks.

### Gate 2 — Minimal implementation
- Implement only the justified production change.
- Keep durable receipt authoritative for single-use consumption.
- Preserve signed audit chain unchanged.
- Fail closed on lookup/verification errors.
- Ensure consume cannot bypass quarantine.
- Reuse existing classification and event stores.

### Gate 3 — Regression/adversarial tests
- Cover all applicable matrix rows.
- Inject faults before commit, after commit, during lookup, and during audit read.
- Test malformed receipts, digest conflicts, DB corruption/unavailability, races, idempotency, restart and snapshots.
- Preserve minimized counterexamples.
- Ensure no exception is silently mapped to `None`/absence.
- Ensure consumption never promotes TECT completion or evidence verification.

### Gate 4 — Static/runtime verification
Run repository-prescribed format, lint, type checks, focused tests, relevant full suites, catalog/schema validation, and Rust/Lean checks only where the changed contract crosses those boundaries.

### Gate 5 — Exact-head CI
- Push to a new feature branch from current main.
- Open a draft PR; do not merge.
- Inspect every required workflow on the exact head SHA.
- Inspect failing/skipped/cancelled/pending job logs.
- Rerun transient failed jobs only when justified.
- Stale results are not current evidence.

### Gate 6 — Independent verification
- Reproduce focused regression tests from a clean checkout/environment.
- Record actor, environment, exact SHA and commands.
- Distinguish independent execution from independent implementation.
- Use Lean only for relevant formal state invariants; an abstract theorem does not prove code correspondence.

### Gate 7 — Curriculum/delivery
- Update Module 14.13, curriculum and continuity register.
- Change universal catalog only through existing governance.
- Record failed hypotheses, exact SHAs, actual logs, coverage numerators/denominators, residual risks and lessons.
- Keep UNDER REVIEW until evidence supports acceptance.
- Produce a draft PR; do not merge.

## Acceptance invariants

- Durable receipt exists ⇒ approval is not reusable.
- Stale in-memory ISSUED cannot bypass durable guard.
- Reconciliation does not fabricate a signed audit event.
- Reconciliation does not mutate prior audit history.
- Receipt absence requires successful integrity-checked lookup.
- Read/verification failure is never interpreted as missing data.
- Consumption does not imply TECT transition completion.
- Digest disagreement/contradiction is quarantined.
- Recovery preserves negative and contradictory evidence.
- Reconciliation is idempotent.
- Every accepted behavior has executable tests and exact-commit evidence.

## Required final report

Repository, branch, PR, base SHA, exact head SHA; baseline reproduction; initial TGA gaps; selected design and rejected hypotheses; changed files/APIs; each eventuality status (NOT_IMPLEMENTED, NOT_TESTED, PASS, FAIL, BLOCKED, justified NOT_APPLICABLE); exact test commands/results; exact-head CI logs; independent reproduction; formal proof scope; six coverage dimensions with numerator/denominator/exclusions; residual risks; curriculum updates; next action.

Never claim success before observing evidence. Never merge. Never convert failed, pending, unknown, or blocked into PASS.


## Current implementation checkpoint — 2026-12-29

A first executable implementation now exists on PR #1058. Inspect the exact current branch head before editing; do not assume the checkpoint SHA remains current.

- `ApprovalRegistry.reconcile_durable_projection` reads through `DurableApprovalConsumptionGuard.verified_lookup`.
- The local reconciliation overlay is separate from signed lifecycle status and excluded from recovery snapshots.
- The consume path checks verified durable state before attempting consumption and rechecks after a durable guard denial.
- Restore reconciles records when a durable guard is supplied.
- Regression cases have been authored for post-commit interruption, idempotency, immutable audit history, snapshot separation, failed reads, digest conflict, malformed receipt, and verified absence.
- These are implementation/test-authoring facts only. They are NOT test-pass evidence. Obtain exact-head CI and clean-checkout execution before claiming any PASS.
- Review API compatibility, all call sites, race behavior, snapshot expectations, Ruff ordering, and failure propagation. Add further cases only after the current tests execute.
