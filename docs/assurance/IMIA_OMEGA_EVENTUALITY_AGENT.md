# IMIA Ω∞ Eventuality Engineering Agent

## Scope

This execution contract applies to PR #1065 (Module 14.16 → UARE-Ω host-verified durable approval receipt adapter). It is a scoped agent workflow, not a claim that all repository eventualities have been enumerated.

## Control loop

`INSPECT → BASELINE → DISCOVER → MODEL → PRIORITIZE → IMPLEMENT → TEST → ATTACK → REPRODUCE → GOVERN → LEARN`

Each phase consumes repository facts and emits versioned evidence. The orchestrator must stop when a required tool, permission, input, or independent verifier is unavailable; it must record the gate as BLOCKED rather than infer success.

## Agent roles

| Agent | Responsibility | Required output |
|---|---|---|
| Orchestrator | Schedule dependencies and enforce gates | Run manifest and disposition |
| Repository intelligence | Inspect exact branch, SHA, diff, workflows, source | Immutable baseline |
| Eventuality discovery | Identify isolated and compound failure modes | Registry updates |
| TGA-Ω | Map components, trust boundaries, state and evidence edges | Gap report |
| Security red team | Attack authentication, replay, rollback, concurrency and recovery | Reproducible counterexamples |
| Implementation | Make minimal scoped changes | Patch and regression tests |
| Verification | Execute targeted and full test suites | Raw command results |
| Independent reproduction | Recheck using a distinct verifier or clean environment | Reproduction record |
| Formal methods | Specify/prove selected invariants | Proof obligations and limitations |
| Evidence auditor | Bind results to exact commit and artifact digests | Evidence manifest |
| Governance | Apply state-transition gates | Explicit decision |
| Curriculum | Preserve failures, fixes and residual gaps | Module update |

Agents may be logical roles executed by one orchestrator; role names do not imply independent implementation or independent verification.

## PR #1065 invariants

1. HMAC key bytes remain inside the host-configured guard.
2. Receipt authentication is distinct from authorization.
3. Missing receipts are distinct from failed verification.
4. Legacy unsigned receipts are never labelled authenticated.
5. Invalid key IDs, MACs, versions and malformed fields fail closed.
6. Caller-constructed adapter results cannot be promoted as verifier output.
7. A receipt result does not authorize actions or promote scientific claims.
8. Verification evidence is valid only for the exact source SHA and configuration tested.
9. HMAC does not prevent deletion or rollback of an older valid database image; an external monotonic trust anchor is required for anti-rollback.
10. In-process provenance markers are API-integrity checks, not isolation against hostile code in the same process.

## Event lifecycle

`DISCOVERED → MODELED → PRIORITIZED → IMPLEMENTED → TESTED → ADVERSARIALLY_TESTED → INDEPENDENTLY_REPRODUCED → VERIFIED → GOVERNED → CLOSED`

Exceptional dispositions: `BLOCKED`, `FAILED`, `INCONCLUSIVE`, `NOT_APPLICABLE`, `ACCEPTED_RISK`, `REOPENED`.

A lifecycle transition requires a timestamp, actor, exact commit, evidence reference and reason. Code completion alone cannot close an event.

## Required execution protocol

1. Fetch live PR metadata and verify head/base SHA.
2. Fetch the complete diff and inspect all affected source, tests and workflows.
3. Capture baseline CI state; queued, skipped or stale jobs are not passes.
4. Compare actual implementation against the registry and update only evidenced gaps.
5. Implement the smallest justified repair; preserve unrelated changes.
6. Run Ruff and the targeted pytest suite locally when an execution environment is available.
7. Run adversarial and fault-injection cases for critical events.
8. Re-run exact-head GitHub Actions and inspect job logs.
9. Reproduce from a clean checkout or distinct verifier where applicable.
10. Generate an evidence manifest bound to the tested SHA.
11. Update the cumulative curriculum and recompute TGA-Ω gaps.
12. Leave merge, approval and release to an explicitly authorized human.

## Acceptance and governance

Statuses are distinct: IMPLEMENTED, TESTED, VERIFIED, INDEPENDENTLY_REPRODUCED, FORMALLY_PROVED, PENDING, BLOCKED. Never collapse these into a single green status.

For this PR, required gates include import/lint checks, guard and adapter tests, UARE tests, malformed/tampered receipt cases, concurrency/recovery tests, exact-head CI, independent reproduction, and explicit residual-risk review. Formal proof is not claimed unless an actual proof artifact is checked.

## Evidence record minimum

Every result records event ID, requirement, test, outcome, source SHA, workflow/job ID, tool and version, environment, artifact digest, assumptions, limitations and timestamp. Never record key material. Never reuse evidence from an earlier SHA after the branch moves.

## Learning loop

For every failed or inconclusive test, preserve the original output, root cause, rejected hypotheses, correction, regression fixture and residual risks. Reopen affected events when dependencies or source change.
