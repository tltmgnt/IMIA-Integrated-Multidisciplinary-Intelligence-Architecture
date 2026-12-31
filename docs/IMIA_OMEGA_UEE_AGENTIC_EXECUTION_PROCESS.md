# IMIA Ω∞ — Universal Eventuality Engineering Agentic Execution Process

**Status:** Proposed executable work plan; implementation and runtime acceptance are pending.
**Authority:** Existing canonical UEE catalog, registry, crosswalk, Rust UEEE kernel, ResearchEventStore, CampaignEvidenceRegistry, and TECT-X.
**Scope:** Reconcile the 200-class conversational eventuality proposal with existing repository inventories without creating a competing canonical taxonomy.

## 1. Mission and non-negotiable boundaries

Build an agentic workflow that discovers, classifies, maps, tests, handles, recovers from, and reports eventualities across IMIA components.

The repository's current authorities remain unchanged:
- `research/p-vs-np/eventuality/EVENTUALITY_CATALOG.json`: canonical E001–E160 identities.
- `research/p-vs-np/eventuality/UNIVERSAL_EVENTUALITY_REGISTRY.json`: implementation/TGA/coverage mapping for canonical events.
- `UEE_CANONICAL_CROSSWALK.json`: 140 operational scenario to canonical-event candidate/review relations.
- `EVENT_SCHEMA.json` and `ResearchEventStore`: occurrence record contract and persistence.
- `CampaignEvidenceRegistry`: independent reproduction evidence.
- `TECT-X`: governed claim and state-transition decisions.
- Existing Rust UEEE execution kernel: execution contract and receipt semantics.

The proposed 200 eventuality classes are **candidate coverage concepts**, not new canonical E-codes. Never append them directly to E001–E160, renumber existing events, replace operational IDs, create a second occurrence store, or self-approve semantic mappings.

## 2. Agent team and authority contracts

| Agent | Responsibility | Forbidden authority |
|---|---|---|
| Ω∞ Supervisor | Orchestration, budgets, gate state | No self-approval or merge |
| Repository Scout | Discover source, tests, workflows, owners | No inferred implementation claims |
| Taxonomy Reconciler | Candidate-to-existing-ID analysis | Cannot approve semantic mappings |
| TGA Analyst | Structural/dependency/gap graph | Cannot claim causal proof from correlation |
| Scenario Designer | Generate testable scenarios | Cannot mark unexecuted scenarios passed |
| Security Sentinel | Threat model and adversarial review | Cannot change policy |
| Runtime Engineer | Implement approved handlers/adapters | No direct protected-branch write |
| Test Engineer | Unit/property/fuzz/fault-injection tests | Cannot certify own implementation independently |
| Recovery Engineer | Retry/replay/rollback/compensation analysis | No blind retry of ambiguous writes |
| Independent Verifier | Fresh-checkout reproduction and evidence review | Must be separate from patch author |
| TECT Controller | Prepare governed decision request | Does not bypass human/host authority |

Every agent invocation must have a typed input/output contract, explicit read/write scope, bounded tools, timeout, retry budget, resource budget, and durable execution identity.

## 3. End-to-end operating process

### Gate 0 — Intake and exact-head snapshot
1. Resolve repository, target branch, PR/issue, current base/head SHAs and worktree state.
2. Record exact source versions and blob digests for all catalogs, schemas, validators, crosswalks, tests, workflows and runtime components.
3. Identify required permissions and human authorization.
4. Stop if source identity or authorization is ambiguous.

**Artifacts:** intake record, source manifest, exact-SHA snapshot.
**Gate:** PASS only when scope and immutable source identity are established.

### Gate 1 — Inventory and authority reconciliation
1. Read canonical E001–E160 catalog and registry.
2. Read the 140-row operational matrix and current crosswalk.
3. Read local domain inventories (for example M13, ALR and other component-scoped event sets).
4. Compare the proposed 200 classes using lexical matching only for candidate discovery.
5. Preserve distinct identity namespaces; record one-to-many and many-to-many candidate relations.
6. Do not convert lexical similarity into semantic mapping or coverage.

**Artifacts:** inventory inventory, duplicate/overlap report, candidate crosswalk delta, explicit unmapped list.
**Gate:** PASS when every candidate is either linked as an unreviewed candidate, marked no candidate, or escalated; no identity collision or authority ambiguity.

### Gate 2 — TGA-Ω topology and gap analysis
For each candidate and affected component, assess ten existing TGA dimensions:
- structural
- functional
- temporal
- dependency
- constraint
- causal
- evidence
- recovery
- governance
- learning

Map source/affected components, state transitions, upstream/downstream dependencies, preconditions, invariants, controls, tests, recovery procedures and evidence references. Distinguish OBSERVED, INFERRED and UNKNOWN causal status. Unknown remains explicit.

**Artifacts:** component-event graph, gap vector, dependency graph, residual-risk register.
**Gate:** no fabricated links; every asserted relation has source evidence.

### Gate 3 — Scenario specification
Each scenario includes:
- stable candidate ID in a noncanonical namespace;
- source taxonomy and source digest;
- trigger, preconditions, initial state and affected components;
- temporal phase and event combinations;
- expected behavior and forbidden outcomes;
- severity rationale and risk;
- detection, classification, containment, recovery and escalation;
- required evidence and verification method;
- applicable TECT-X policy and human authorization boundary;
- test fixture, oracle and reproducibility instructions.

Generate pairwise and risk-based combinations first; use targeted higher-order combinations for critical interactions. Do not attempt an unbounded Cartesian product.

**Artifacts:** schema-valid scenario set, test plan, risk-prioritized schedule.
**Gate:** every scenario is deterministic enough to test or explicitly marked exploratory.

### Gate 4 — Implementation design and hypothesis review
1. Reproduce current behavior before modifying code.
2. Compare at least two plausible approaches for material gaps.
3. Prefer the smallest compatible change.
4. Reuse the Rust UEEE execution kernel and existing stores.
5. Add handlers only after verifying real component contracts.
6. Keep Python tooling as thin adapters unless repository architecture requires otherwise.
7. Define rollback, compensation, idempotency and ambiguous-outcome semantics before write-capable changes.

**Artifacts:** design decision record, threat model, patch plan, test matrix.
**Gate:** design review and required authorization obtained.

### Gate 5 — Implementation
1. Implement typed contracts and scenario adapters.
2. Bind execution to exact source commit, inventory digest, handler version and environment.
3. Persist occurrences through ResearchEventStore.
4. Keep independent reproduction records in CampaignEvidenceRegistry.
5. Route governed transitions through TECT-X.
6. Preserve raw evidence and append linked attempts; never overwrite prior occurrence history.
7. Keep execution receipts non-promotional unless a separately authorized TECT-X transition occurs.

**Artifacts:** minimal patch, migrations if approved, handler registry changes, execution receipts.
**Gate:** no new authority, store or identity namespace is silently introduced.

### Gate 6 — Verification and adversarial testing
Run applicable:
- schema and catalog validation;
- unit and integration tests;
- property-based and mutation tests;
- fuzzing and malformed-input tests;
- temporal/state-transition tests;
- pairwise and targeted multi-event interaction tests;
- fault injection for process, storage, network and worker failures;
- concurrency, idempotency, replay and recovery tests;
- security and authorization tests;
- stale-SHA and provenance tests.

Test positive, negative, boundary, cancellation, timeout, duplicate, partial-commit, retry-exhaustion and unknown-event paths.

**Gate:** a scenario is PASS only with a real test, successful exact-head run, implementation reference and evidence digest. NOT_TESTED, NOT_IMPLEMENTED, BLOCKED, UNKNOWN and missing evidence never count as PASS.

### Gate 7 — Independent reproduction
A separate verifier uses a fresh checkout/environment and independently checks selected high-risk behavior, expected outputs, evidence digests and source identity. Record independence limits (same operator, same implementation, same environment, shared dependencies).

**Gate:** verifier is not the patch author; disagreements remain unresolved and block acceptance.

### Gate 8 — TECT-X decision and release
Prepare a dossier containing source SHAs, scenario versions, candidate mappings, gap changes, test results, failures, raw evidence references, independent reproduction, residual risks and scope limitations.

Possible dispositions: ACCEPT, REJECT, REVALIDATE, ESCALATE, BLOCKED, INCONCLUSIVE or SUPERSEDED, according to the existing policy contract. Never invent a new disposition enum without a schema/version migration.

No autonomous merge, protected-branch change, scientific claim promotion or consequential external action. Those require the existing explicit human/host authorization.

### Gate 9 — Learning and continuous reassessment
1. Preserve every confirmed failure as a regression scenario.
2. Propose new candidate classes without silently canonizing them.
3. Recompute affected TGA dimensions after accepted changes.
4. Invalidate stale test receipts when source, schema, handler, policy or dependencies change.
5. Re-run impacted tests based on dependency graph and risk.
6. Publish coverage by dimension and domain, including denominators and NOT_APPLICABLE rationale.

## 4. Candidate lifecycle

`DISCOVERED → TRIAGED → CANDIDATE → MAPPED_PENDING_REVIEW → REVIEWED`
  
Alternative terminal/side states: `DUPLICATE_CANDIDATE`, `NO_MAPPING_REVIEWED`, `REJECTED_CANDIDATE`, `DEFERRED`, `SUPERSEDED`.

This is a workflow proposal, not a replacement for existing event or TECT-X enums. Candidate lifecycle must remain separate from canonical event identity, occurrence lifecycle and claim governance.

## 5. Coverage and metrics

Report each of the six established UEE dimensions separately:
1. detection
2. classification
3. handling
4. evidence persistence
5. recovery
6. governance

Also report scenario-specification completeness, transition coverage, interaction coverage, security coverage, independent reproduction coverage and unknown-event handling.

`coverage = passing applicable scenarios / applicable scenarios`

Always publish numerator, denominator, exclusions, exact tested SHA and evidence references. A high aggregate must not hide a critical domain gap. Mapping is not implementation; implementation is not tested; tests are not independent reproduction; reproduction is not TECT-X acceptance.

## 6. Failure and recovery rules

| Failure | Required behavior |
|---|---|
| Catalog/schema digest changed | Invalidate dependent candidate mapping and regenerate |
| Unknown event ID | Preserve as unclassified occurrence; block dependent promotion |
| Ambiguous semantic mapping | Keep candidate unreviewed; request human review |
| Handler missing | NOT_IMPLEMENTED; no dispatch |
| Authorization absent/revoked | Fail closed |
| Worker crash | Resume only from verified checkpoint |
| Lost write response | Read authoritative state before retry |
| Duplicate delivery | Deduplicate by durable operation identity |
| Concurrent state change | Reconcile; do not overwrite |
| Evidence persistence failure | Fail closed; retain safe local diagnostics where permitted |
| Independent verifier disagreement | QUARANTINE/ESCALATE under existing policy |
| Retry budget exhausted | Stop and escalate |
| Unknown failure | Contain, preserve evidence, mark UNKNOWN and escalate |

## 7. Required deliverables

- exact-head source and authority manifest;
- candidate-to-existing-taxonomy reconciliation report;
- versioned machine-readable scenario set;
- TGA-Ω component/event/dependency graph;
- risk-ranked test plan and combination strategy;
- implementation and tests;
- failure-injection and recovery report;
- six-dimension coverage report;
- independent reproduction dossier;
- TECT-X decision request;
- updated agent curriculum and regression library.

## 8. Acceptance checklist

- [ ] Canonical E001–E160 IDs unchanged.
- [ ] Existing 140 operational scenario IDs unchanged.
- [ ] Existing module-local IDs remain local.
- [ ] No competing event/evidence store created.
- [ ] Candidate mapping is not represented as approved mapping.
- [ ] Unknown events are preserved and fail closed.
- [ ] All coverage states are evidence-backed and exact-SHA bound.
- [ ] Recovery and duplicate handling are tested.
- [ ] Independent review is separated from implementation.
- [ ] TECT-X and human authorization boundaries are preserved.
- [ ] Fresh CI and independent reproduction completed.
- [ ] Residual gaps and limitations are explicit.

**Current disposition:** PROCESS SPECIFICATION ADDED; executable integration, tests and independent acceptance remain pending.
