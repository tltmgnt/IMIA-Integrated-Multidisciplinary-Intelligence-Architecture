# IMIA Ω∞ Agentic PR Repair — Operating Process

**Purpose:** a repeatable, evidence-gated engineering agent for diagnosing, repairing, testing, independently challenging, and reporting on a user-designated GitHub pull request.

**Status:** operating model and Copilot agent profile authored. Existing Python controller, model planner, sandbox executor, multi-role review coordinator, and workflow adapters are reusable foundations. This document does not claim a fully deployed multi-agent service or unattended GitHub mutation.

## 1. System composition

| Layer | Existing implementation | Responsibility | Boundary |
|---|---|---|---|
| Deterministic intake | `pr_repair_agent.py` | Validate PR/run/head/log evidence; classify known failure signatures | Unknown causes escalate |
| Model planning | `pr_repair_runtime.py` | Generate structured diagnosis and unified diff | Model cannot choose commands or authorize writes |
| Sandbox execution | `BubblewrapRepairExecutor` in `pr_repair_runtime.py` | Apply patch and run host-selected argv in isolated workspace | No credentials, network, GitHub write, or merge |
| Repair policy | `pr_repair_orchestrator.py` | Validate path scope, authorization, checks, independent review, and event-chain records | Host supplies authorization |
| Multi-role review | `tect_pr_repair.py` | Coordinate seven source-SHA-bound review reports | In-process adapters are not security-isolated |
| Campaign triage | `pr_repair_campaign.py` | Classify bounded PR campaigns and preserve report digest | Not a GitHub write executor |
| GitHub evidence | `github_repair_workflow.py` and `github_repair_adapter.py` | Normalize workflow evidence and observe exact-head PR/check/job/log state | Read-only observer; logs are bounded and redacted |
| Authorized branch writer | `github_repair_writer.py` | Apply host-authorized UTF-8 replacements to an existing open PR head branch | Fast-forward-only ref update; no default-branch writes, PR creation, approval, or merge |
| CI | `.github/workflows/agentic-repair-runtime.yml` | Test planner, sandbox, policy, and adapter contracts | CI success is software evidence only |
| Agent instructions | `.github/agents/imia-omega-universal-pr-repair.agent.md` | Govern the operator/agent execution sequence | Requires a compatible agent host and configured tools |

## 2. End-to-end process

`INTAKE → OBSERVE → EVIDENCE_GATE → DIAGNOSE → PLAN → AUTHORIZE → PATCH → FOCUSED_TEST → ADVERSARIAL_TEST → FULL_CI → INDEPENDENT_REPRODUCTION → TECT_X_REVIEW → REPORT`

### Phase 0 — Intake and pin

- Require repository and PR number from the user or an explicitly supplied task.
- Fetch live PR metadata and capture base/head SHA, state, branch, changed paths, mergeability, and draft status.
- Bind all evidence to the exact head SHA and create a run identifier.
- Re-check the head before every write. Any drift invalidates downstream evidence.

### Phase 1 — Observe and inventory

- Read complete PR diff, reviews, affected code, tests, schemas, workflow definitions, docs, and adjacent contracts.
- Enumerate all relevant workflow runs for the exact head and correct event type.
- Fetch job lists, failed steps, logs, annotations, artifacts, and dependency results.
- Distinguish workflow-dispatch/no-job failure from a failing step inside a job.
- Mark missing or inaccessible evidence as BLOCKED, not as a guessed diagnosis.

### Phase 2 — Diagnose with TGA-Ω

For each failure classify structural, relational, functional, dependency, temporal, causal, constraint, and epistemic gaps. Record exact log evidence, source location, causal chain, competing hypotheses, falsifying checks, confidence, and unknowns. Unknown signatures escalate.

### Phase 3 — Plan and authorize

Produce a minimal path-scoped plan with regression coverage, verification commands, risk, and rollback. Host policy supplies repository, PR, exact base SHA, allowed paths, limits, expiry, and test commands. The model cannot grant itself authority.

### Phase 4 — Patch safely

- Use a disposable workspace/branch and re-check live PR state and head SHA.
- Apply one coherent repair at a time.
- Reject path traversal, symlinks, binary/mode changes, unapproved paths, and unexpected file count/diff size.
- Add a test that fails against the defective behavior.
- Record parent/result SHA, changed paths, and patch digest.
- Do not rewrite shared history, bypass branch protections, or push to main.

### Phase 5 — Verify in dependency order

1. Syntax, formatting, lint, type, and schema checks.
2. Focused regression test.
3. Affected module/package suite.
4. Adversarial and failure-injection tests.
5. Integration and cross-language checks where applicable.
6. All required GitHub checks on the exact candidate SHA.
7. Clean-checkout independent reproduction by a worker that did not author the patch.

A skipped, queued, cancelled, missing, stale, or dependency-skipped gate is not a pass. Each receipt includes the exact SHA, command/run/job, toolchain, exit status, and log/artifact reference.

### Phase 6 — Independent challenge and TECT-X

A separate reviewer examines the diff and evidence graph, including error paths, replay, concurrency, crash recovery, authorization, source drift, and test adequacy. TECT-X returns ACCEPT_FOR_INDEPENDENT_REVIEW, REJECT, REVALIDATE, ESCALATE, or BLOCKED. Merge is always a separate human-controlled action.

### Phase 7 — Preserve and report

Persist append-only events, attempt budgets, idempotency keys, evidence references, and artifact digests using the approved durable journal. On restart, verify the journal and artifacts, re-read GitHub, reconcile uncertain mutations, and resume only from a safe checkpoint.

## 3. Universal eventuality coverage

Each target repair must assess, where relevant:

- normal success and expected failure;
- malformed, missing, duplicated, reordered, replayed, stale, and tampered inputs;
- unavailable dependencies, rate limits, permission loss, revoked credentials, and API errors;
- concurrency, race conditions, partial writes, duplicate delivery, and idempotency;
- timeout, cancellation, worker crash, host restart, and ambiguous in-flight mutations;
- rollback failure, branch protection rejection, and unexpected merge-base drift;
- missing, skipped, stale, contradictory, or unverifiable evidence;
- false-positive tests, overbroad path scope, and claims beyond what the checks establish.

Record non-applicable scenarios with rationale; do not silently omit them.

## 4. Retry and stop policy

- At most two repair attempts per root cause; attempt two needs a new evidence-backed hypothesis.
- At most one retry for infrastructure-only failures.
- At most three workflow attempts per candidate SHA.
- Stop on source SHA drift, authorization expiry, secret exposure, artifact-integrity failure, unexpected paths, or unsafe rollback.
- Persist counters so restart or worker reassignment cannot reset them.

## 5. Evidence and acceptance vocabulary

| Term | Minimum evidence |
|---|---|
| IMPLEMENTED | Change committed to the intended branch |
| TESTED | Actual test command/workflow completed and result recorded |
| VERIFIED | All required exact-head software gates pass and independent review is complete |
| INDEPENDENTLY_REPRODUCED | Separate worker clean-checkout replayed prescribed checks and compared results |
| ACCEPTED | Explicit authorized TECT-X/human acceptance under the governing policy |

A green CI run does not prove a theorem, scientific result, security property outside its tested scope, or production readiness.

## 6. First deployment milestones

| Milestone | Deliverable | Acceptance evidence |
|---|---|---|
| A1 | Universal agent profile | Agent instructions reviewed and available in `.github/agents/` |
| A2 | Process map and evidence contract | This document and traceability to existing modules |
| A3 | Agent profile validation | Repository markdown/frontmatter checks or human review |
| A4 | End-to-end GitHub adapter | Read-only live PR/run/log adapter bound to exact head SHA |
| A5 | Durable run journal integration | Restart, duplicate, tamper, and crash-recovery tests |
| A6 | Isolated multi-agent workers | Distinct identities, isolated credentials/workspaces, independent receipts |
| A7 | Governed PR-branch write adapter | Implemented host-authorized existing-PR branch writer with head rechecks and fast-forward-only update; concurrency and idempotency hardening still require CI/review |
| A8 | Independent clean-checkout reproducer | Exact-head reproduction receipt |
| A9 | Release gate | All failure-injection cases pass; independent security review; human approval |

**Current deployment status:** A1–A2 are present from PR #1230; A7 now has an initial host-authorized branch-writer implementation. The writer has not yet passed repository CI or independent security review. A4–A6 and A8–A9 remain separate deployment gates. The adapter is a controlled PR-branch mutation capability, not an unattended agent service; approval and merge remain human-controlled.


## 7. Active runbook — PR #1233 authorized branch writer

**Target:** `tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture#1233`  
**Branch:** `feat/imia-omega-authorized-pr-branch-writer`  
**Known checkpoint SHA:** `f6ef26007c9d033537fa053ae9603f1e29321b78`  
**Disposition:** BLOCKED until current-head CI, writer hardening, and independent review are complete.

### 7.1 First execution actions
1. Re-fetch PR #1233 and record live state, base/head refs and SHAs, changed files, review threads, and required checks.
2. Re-fetch all workflow runs for the exact live head. Retrieve jobs, steps, annotations, and full logs; queued/skipped/cancelled/missing checks are not passes.
3. Verify the original UP035 and I001 lint findings are absent on that exact SHA.
4. Inspect the complete writer diff and existing test suite before changing code.
5. Generate a TGA-Ω failure graph and a SHA-bound repair dossier before implementation.

### 7.2 Writer security acceptance matrix

| ID | Eventuality | Required expected behavior |
|---|---|---|
| W01 | Closed or merged PR | Refuse mutation |
| W02 | PR head SHA drift | Refuse; re-observe and re-authorize |
| W03 | Branch ref drift | Refuse; no force update |
| W04 | Fork head | Refuse unless separately authorized fork policy exists |
| W05 | Default branch or base branch target | Refuse |
| W06 | Custom repository default branch | Discover from repository metadata and refuse |
| W07 | Traversal, encoded traversal, malformed path | Refuse before GitHub write |
| W08 | Symlink, submodule, special file | Refuse unless explicitly supported and tested |
| W09 | Executable or nonstandard Git mode | Preserve exact original tree mode |
| W10 | Invalid Base64 / invalid UTF-8 | Strict decode and fail closed |
| W11 | Before/after digest mismatch | Refuse before tree/commit/ref mutation |
| W12 | Duplicate operation/retry | Durable operation ID and idempotency record; no duplicate commit |
| W13 | Untrusted API origin or redirect | Refuse; never forward token |
| W14 | Oversized or malformed API response | Bounded read and schema validation |
| W15 | HTTP 401/403/404 | Fail closed; no blind retry |
| W16 | HTTP 409/422 | Treat as conflict/rejection; re-observe |
| W17 | HTTP 429/5xx/timeout | Mark outcome uncertain; inspect ref before any retry |
| W18 | Concurrent branch update | Non-force update; reconcile observed ref |
| W19 | Lost response after PATCH | Read ref; candidate SHA means committed, old SHA means retry only after reauthorization, any other SHA means escalate |
| W20 | Secret in exception/log/report | Redact and fail; token never enters model/sandbox/artifacts |
| W21 | Candidate commit created but ref update rejected | Report orphan candidate; do not claim branch changed |
| W22 | CI queued/skipped/stale after write | Remain BLOCKED/REVALIDATE |
| W23 | New commit after successful checks | Invalidate prior receipts and rerun all required checks |
| W24 | Independent reviewer missing/self-review | No ACCEPT |
| W25 | Partial suite or local-only tests | Report partial; no VERIFIED claim |

### 7.3 Required repair and test order
- **R1 — Exact-head evidence:** PR snapshot, diff, workflow/job/step logs, and current check conclusions.
- **R2 — Static correctness:** resolve only observed lint/type/schema failures; preserve tests and workflow protections.
- **R3 — Writer hardening:** strict Base64; mode preservation; API origin/redirect trust; response limits/schema; durable idempotency; ambiguous-write reconciliation.
- **R4 — Regression and adversarial tests:** cover W01–W25 with explicit non-applicability rationale where necessary.
- **R5 — Local verification:** use actual pyproject/workflow commands, exact environment and exit codes.
- **R6 — Branch write:** explicit host/human authorization bound to the latest head and path scope; never force.
- **R7 — Remote verification:** re-fetch new head; fresh CI on that SHA; independent clean-checkout reproduction.
- **R8 — TECT-X decision:** ACCEPT only for the software repair scope after every required evidence gate passes; otherwise REVALIDATE, REJECT, ESCALATE, or BLOCKED.

### 7.4 Safety caveat
A preflight GET followed by a non-forced Git ref update is not a true compare-and-swap expected-SHA operation. It protects against non-fast-forward history rewrites but does not eliminate every race. The implementation must document and test this limitation; do not overstate it as atomic concurrency control.

### 7.5 PR #1233 roadmap

| Milestone | Status |
|---|---|
| P0 — Universal agent profile and role contracts | Existing foundation; PR-specific assignment added |
| P1 — Exact-head GitHub evidence | Revalidation required |
| P2 — Two original lint corrections | Committed at checkpoint; latest-head CI confirmation pending |
| P3 — Strict parsing and Git mode preservation | Pending |
| P4 — Idempotency and ambiguous-write recovery | Pending |
| P5 — W01–W25 adversarial regression coverage | Pending |
| P6 — Full local/remote validation | Pending |
| P7 — Independent security review/reproduction | Pending |
| P8 — TECT-X acceptance dossier | BLOCKED |

Do not merge PR #1233. This agent can prepare and validate a repair, but merge remains a separate human-controlled decision.