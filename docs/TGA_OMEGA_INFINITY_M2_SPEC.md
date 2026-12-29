# TGA-Ω∞ Milestone 2 — Verified Gap Transformation

**Status:** Proposed engineering specification  
**Branch:** `feat/tga-omega-m2-verified-transformation`  
**Base commit:** `3f659250c96cb14d094f66b4e4c617f3c05e74d5`  
**Disposition:** Design only; no autonomous execution or scientific acceptance is enabled by this document.

## 1. Objective

Extend IMIA's existing target-relative topology comparison and bounded recursive gap analysis into an auditable, fail-closed transformation lifecycle:

`Represent → Discover → Decompose → Plan → Authorize → Execute → Verify → Govern → Reassess`

The milestone is not complete when a gap is merely absent from a later report. It is complete only when the same gap identity is reconciled against a version-bound post-state and the required independent evidence supports the declared closure disposition.

## 2. Existing capabilities and non-duplication rule

The current repository already contains multiple relevant foundations:

- `imia.tga_omega`: explicit current/target comparison, recursive caller-defined gap hierarchy, bounded traversal, and explicit incomplete statuses.
- `imia.tic`: target-relative gap diagnostics, GSI, resolution-plan proposals, simplicial complexes, persistent homology, and benchmark/annotation tooling.
- Existing research, evidence-ledger, theorem-obligation, and TECT-X governance modules.

Milestone 2 MUST inventory and reuse these capabilities through narrow adapters. It MUST NOT create a competing graph model, duplicate GSI, or silently replace existing report schemas. Before implementation, record exact module/API ownership and compatibility tests.

## 3. Scope

### 3.1 Versioned system-state contract

Define a versioned state envelope containing:

- state ID and schema version;
- domain and representation profile;
- canonical node and relationship identifiers;
- directedness and relationship semantics;
- declared constraints and units where applicable;
- evidence references and evidence-status requirements;
- uncertainty declarations and provenance references;
- source revision, input digest, and capture timestamp;
- explicit unknown, unavailable, and not-applicable values.

Do not treat absent fields as false or zero. Reject ambiguous normalization and unresolved identifier collisions. Preserve the existing undirected TGA profile as a compatibility adapter, not as a universal semantic assumption.

### 3.2 Gap identity and discovery

A gap record MUST contain:

- deterministic gap ID derived from canonical scope and gap semantics;
- gap class and affected entities/relations;
- baseline and target state digests;
- originating comparison and source references;
- severity/priority as a separately labelled heuristic, if supplied;
- uncertainty and unresolved assumptions;
- dependencies and blocking relations;
- status and lifecycle history.

Discovery may identify only differences supported by registered representation rules. Semantic, causal, and domain-specific gaps require declared validators or explicitly marked hypotheses. A graph mismatch is not automatically a causal defect.

### 3.3 Recursive decomposition

The engine may propose child gaps using registered decomposition strategies. Each child MUST retain parent lineage, scope, derivation rule, and evidence references. The engine MUST detect:

- cycles and duplicate identities;
- depth, node, time, and memory budget exhaustion;
- non-progressing decompositions;
- contradictory child requirements;
- uncovered parent obligations;
- overlap and double-counting;
- irreducible or underspecified gaps.

A parent cannot be declared decomposed-complete merely because children were emitted. A decomposition-coverage report must show which parent obligations are covered, uncovered, overlapping, or unresolved. Budget exhaustion yields INCOMPLETE, never success.

### 3.4 Competing transformation plans

Generate zero or more candidate plans from registered operators. Each plan contains:

- plan ID and exact source-state digest;
- preconditions and applicability evidence;
- ordered actions and dependency graph;
- expected postconditions;
- resource, time, and risk estimates with provenance;
- safety constraints and required permissions;
- rollback/compensation strategy;
- verification protocol and falsification conditions;
- uncertainty and unsupported assumptions.

Rankings are transparent decision-support heuristics, not probabilities of success. Preserve incomparable candidates and disclose trade-offs. Do not invent empirical outcome estimates.

### 3.5 Authorization and execution

Execution MUST be disabled by default. A policy adapter must authorize the exact plan digest, scope, operator set, resource budget, and permission set. Reauthorization is required if any bound input changes.

The first implementation should provide a deterministic dry-run executor and a sandbox-only adapter contract. Live external, laboratory, production, financial, or destructive actions are out of scope without a separately reviewed policy and safety gate.

Every action produces an immutable execution receipt containing action ID, plan digest, before/after state digests, result, timestamps, environment identity, logs/artifact digests, and failure/rollback disposition. Retries must be idempotent or explicitly recorded as new attempts.

### 3.6 Independent verification

Verification is separate from planning and execution. A verifier MUST receive the exact plan, baseline, candidate post-state, operator/version metadata, and expected postconditions. Verification should include, as applicable:

- schema and invariant validation;
- postcondition checks;
- regression and adversarial tests;
- independent replay or reproduction;
- comparison against an independent reference implementation;
- proof obligations for narrowly formalizable claims.

A successful executor receipt is not a verification result. A digest proves byte identity, not correctness. Caller-declared VERIFIED labels are not authenticated unless the trust boundary explicitly validates signatures and trust roots.

### 3.7 Gap closure reconciliation

A gap may be classified as:

- `OPEN`
- `PLANNED`
- `AUTHORIZED`
- `EXECUTED_UNVERIFIED`
- `VERIFICATION_PENDING`
- `CLOSED_VERIFIED`
- `REJECTED`
- `INCONCLUSIVE`
- `BLOCKED)
- `REOPENED)

Closure MUST bind the original gap ID, baseline digest, target digest, plan digest, execution receipt(s), verification report digest, and policy version. A newly missing gap, changed target, stale evidence, changed source, or failed verification prevents closure. Reopening preserves the prior history and adds a new event; it never overwrites the previous disposition.

### 3.8 Governance

TECT-X remains the authority for claim-state transitions. TGA reports and transformation outcomes are inputs, not acceptance authority. No automated transition to SUPPORTED or REPRODUCED may occur solely because a structural comparison reports zero declared gaps.

## 4. Architecture boundaries

Use explicit interfaces rather than a monolith:

1. StateRegistry — canonical state envelopes and schema compatibility.
2. GapAdapter — adapters for existing TGA-Ω and TIC reports.
3. DiscoveryEngine — typed, rule-backed gap generation.
4. DecompositionEngine — bounded child-gap proposals and coverage accounting.
5. PlanEngine — candidate transformation plans and transparent ranking.
6. PolicyGate — exact-digest authorization and permission checks.
7. Executor — dry-run first; sandbox adapter contract.
8. VerificationEngine — independent postcondition and reproduction checks.
9. ClosureReconciler — append-only lifecycle and closure decisions.
10. TECTAdapter — governance requests and dispositions.

The interfaces should be language-neutral JSON Schema contracts, with Rust as the primary executable implementation where the repository's existing architecture supports it. Python adapters may preserve compatibility with current IMIA modules. Lean should formalize selected invariants and transition properties, not be used to claim that arbitrary software execution is proved correct.

## 5. Required invariants

- **I1 Identity:** Every gap and artifact has a stable, scope-bound identity.
- **I2 Binding:** Every plan and receipt binds exact source and target digests.
- **I3 Authorization:** No execution occurs without authorization for the exact plan digest.
- **I4 No silent closure:** Gap disappearance alone never implies closure.
- **I5 Independent verification:** Execution and verification are distinct roles and records.
- **I6 Append-only history:** State transitions preserve prior events and evidence.
- **I7 Fail-closed limits:** Any exhausted budget or missing required evidence yields an incomplete/non-success disposition.
- **I8 Staleness:** Changed source, target, policy, operator, or verifier invalidates affected evidence unless an explicit compatibility rule proves it remains applicable.
- **I9 No unsupported inference:** Structural correspondence does not imply semantic equivalence, causality, scientific validity, or theorem proof.
- **I10 Governance separation:** TGA cannot authorize claim promotion.

## 6. Adversarial and eventuality matrix

Tests MUST cover at least:

| Class | Required cases |
|---|---|
| Input | malformed schema, unknown versions, duplicate IDs, invalid endpoints, unit mismatch |
| Topology | direction mismatch, parallel edges, isolated nodes, disconnected components, self-loops |
| Decomposition | cycles, duplicate child IDs, empty decomposition, non-progress, uncovered parent, overlap |
| Budgets | depth, node, wall-clock, memory, output-size exhaustion |
| Planning | no applicable operator, conflicting preconditions, impossible postconditions, cost overflow |
| Authorization | missing, expired, wrong-scope, stale-plan, revoked, wrong-policy approval |
| Execution | crash before action, crash after action, partial completion, duplicate retry, rollback failure |
| Verification | forged receipt, mismatched digest, stale verifier, nondeterministic replay, false positive |
| Closure | gap removed without evidence, target changed, evidence revoked, source drift, gap reappears |
| Governance | attempted unauthorized promotion, contradictory reviewer outcomes, missing independent review |

Property-based and metamorphic tests should assert determinism where promised, stable identity under irrelevant ordering, and correct invalidation under material changes.

## 7. Benchmark and novelty protocol

Novelty claims must be empirical and scoped. Compare against:

- the existing IMIA TGA-Ω implementation;
- TIC's existing gap diagnostics and resolution plans;
- suitable literature-gap discovery baselines such as ROAD-tv, only on comparable tasks and datasets;
- simple graph-difference and rule-based planning baselines.

Benchmark dimensions:

- gap precision/recall against blinded expert annotations;
- decomposition coverage and false decomposition rate;
- plan feasibility and postcondition success;
- false closure rate;
- stale-evidence detection;
- independent reproduction rate;
- runtime, memory, and budget-exhaustion behavior;
- annotation agreement and domain transfer.

Use preregistered, domain-stratified datasets with train/validation/test separation, blinded annotators, held-out evaluation, and independent reproduction. Report confidence intervals only when the sampling design supports them. Do not compare unlike tasks or present synthetic fixtures as scientific performance evidence.

## 8. Acceptance gates

- [ ] Existing TGA/TIC inventory and API ownership documented.
- [ ] Versioned state and gap schemas published with compatibility fixtures.
- [ ] Stable gap identity and provenance tests pass.
- [ ] Recursive proposal engine reports decomposition coverage and all budget truncations.
- [ ] Dry-run planner emits competing, digest-bound plans.
- [ ] Authorization gate rejects stale or mismatched plan digests.
- [ ] Sandbox executor emits complete immutable receipts.
- [ ] Independent verifier detects injected false-success and stale-evidence cases.
- [ ] Closure reconciler rejects disappearance-only and unverified closure.
- [ ] TECT adapter preserves governance separation.
- [ ] Adversarial, property-based, regression, and full CI suites pass on exact PR head.
- [ ] Independent reproduction artifact is retained and bound to exact source revision.
- [ ] Novelty and benchmark claims are limited to observed, reproducible results.

## 9. Non-goals and prohibited claims

This milestone does not by itself establish universal intelligence, autonomous scientific discovery, causal inference, semantic equivalence, safety certification, mathematical proof, or a guaranteed 10/10 score. It does not claim superiority to ROAD-tv or other systems before comparable independent evaluation.

## 10. Delivery sequence

- **M2.0:** Inventory, architecture ownership, state/gap schemas.
- **M2.1:** Stable gap identity, rule-backed discovery, provenance.
- **M2.2:** Recursive decomposition proposals and coverage accounting.
- **M2.3:** Competing digest-bound plans and deterministic dry-run.
- **M2.4:** Exact-plan authorization and sandbox executor receipts.
- **M2.5:** Independent verification and adversarial false-success tests.
- **M2.6:** Closure reconciliation, stale-evidence invalidation, TECT governance.
- **M2.7:** Held-out benchmarks, independent reproduction, release review.

Each submilestone requires its own exact-head test evidence. No stage inherits a pass from an earlier commit.
