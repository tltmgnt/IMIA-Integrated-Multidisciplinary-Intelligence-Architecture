# E14/E15 Agentic Repair Process — PR #1177

## Mission and assurance boundary

Repair and verify the E14 aggregate declaration exporter in PR #1177. The intended scope is **source-located declarations belonging to IMIA-origin modules loaded by the aggregate `formal/lean/IMIA.lean` import graph**. This process does not silently expand that claim to every Lean file in the repository, Mathlib, all transitive imported libraries, informal mathematical correctness, or theorem validity.

The process must complete the full evidence chain:

`pinned Lean toolchain → imported module build → aggregate declaration export → closure/scope checks → commit-bound source inventory → E15 independent inventory verification → E14 provenance validation → artifact inspection → adversarial checks → exact-head CI → clean reproduction → human/TECT-X review`

A compiler fix alone is not acceptance. Unknown, skipped, stale, contradictory, or unavailable evidence is not a pass.

## Baseline incident record

- Repository: `tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture`
- PR: [#1177](https://github.com/tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture/pull/1177)
- Branch: `feat/e14-repository-declaration-inventory`
- Head when this process was created: `9e9742a99a2ab5b84d3b2b1f66a1e1b52cc1c095`
- Base SHA: `1a348593ee0895ee7c3f7866fcc929ca9bc7d2b3`
- Pinned Lean toolchain: `leanprover/lean4:v4.37.1`
- Failing incident supplied by the user: run `52811082455`, job `163472701366`
- Repair commit for that incident: `9e9742a99a2ab5b84d3b2b1f66a1e1b52cc1c095`
- New exact-head E14 run observed: `52814489618`, job `163484304823`

### Root cause and repair already applied

The supplied failure reported that the mutable local counter `candidates` could not be mutated in the aggregate declaration loop at `DependencyExport.lean:102`. The counter was renamed consistently to `candidateCount` at declaration, increment, and JSON scope-summary serialization.

This is a candidate compiler repair, not a verified resolution. On the last inspection of run `52814489618`, checkout and pinned Lean installation had passed, while **Build imported IMIA modules** was still in progress. Closure regression, aggregate export, scope validation, inventory, E15, provenance, and artifact upload were pending. Refresh this snapshot before acting; never treat this historical status as current.

## Agent roles and separation of duties

These roles define required responsibilities. Unless separate authenticated workers and isolation controls are implemented and evidenced, they are logical roles, not a claim of deployed autonomous agents or secure worker isolation.

1. **Coordinator / state controller** — freezes PR/base/head, assigns bounded tasks, tracks state and invalidates stale evidence. Cannot approve its own patch.
2. **Incident investigator** — retrieves complete run/job/step logs and identifies the earliest causal diagnostic, separating root errors from cascades.
3. **Lean API and compiler specialist** — validates Lean 4.37.1 syntax, elaboration behavior, environment metadata APIs, source-range APIs, and pretty-printer behavior with minimal pinned-toolchain probes.
4. **Scope and completeness analyst** — checks the meaning of the aggregate import graph, module ownership, declaration enumeration, exclusions, source-range omissions, and candidate/exported counts.
5. **Implementation worker** — changes only approved files on the PR branch, conditional on the observed head/blob SHA.
6. **Rust contract engineer** — tests strict parsing, schema invariants, path handling, inventory binding, declaration identity, source ranges, dependency closure, and fail-closed behavior.
7. **E15 independent verifier** — verifies source inventory through an implementation/method sufficiently independent of E14 generation; discloses shared libraries and common-mode risks.
8. **Adversarial reviewer** — mutates records, source, inventory, counts, modules, and artifacts; must not be the patch author.
9. **Independent reproducer** — starts from a clean checkout, independently installs the pinned toolchain and reproduces the relevant workflow without relying on generated artifacts from the original run.
10. **Evidence curator** — records exact commits, run/job IDs, commands, results, artifact names/digests, and evidence dependencies.
11. **TECT-X governance controller** — applies conjunctive acceptance gates and records ACCEPT/REJECT/REVALIDATE/ESCALATE/BLOCK.
12. **Human mathematical reviewer** — assesses only the correspondence between the exported Lean declarations and the intended mathematical/specification claims; does not infer truth from exporter success.

## Controlled lifecycle

Allowed primary states:

`NEW → BASELINED → DIAGNOSING → REPAIR_PROPOSED → REPAIR_APPLIED → VERIFYING`

Terminal or holding states:

- `BLOCKED`: a mandatory condition failed or evidence is missing.
- `REVALIDATING`: a new repair or evidence-producing action is underway.
- `ACCEPTED_NARROW_SCOPE`: every mandatory gate passed on one exact head and human review is recorded.

Any source, toolchain, lockfile, workflow, fixture, schema, or inventory-policy change invalidates all dependent evidence. A blocked task cannot jump directly to accepted. Merge authority is separate and is not granted by this process.

## Execution protocol

### Phase 0 — Baseline and evidence freeze

- Fetch PR metadata, base SHA, current head SHA, branch, draft/open/merged state, changed files, and required checks.
- Fetch the supplied incident's run, job, all steps, and full logs.
- Fetch all runs associated with the current exact PR head; distinguish pull-request and push-triggered runs.
- Record the exact `formal/lean/lean-toolchain`, `lake-manifest.json`, workflow file, root aggregate import file, exporter, and audit driver.
- Confirm each run's head SHA and checkout identity. A successful run for another SHA is stale.
- Never combine results from different heads into a passing evidence dossier.

### Phase 1 — Diagnose the first causal failure

- Find the earliest causal error in the full compiler/test log.
- Distinguish the failing Lean target from the fixture target; one building does not imply the other builds.
- Inspect the exact source line and surrounding namespace, imports, mutable bindings, monadic context, and API signatures.
- Reproduce the failure with the repository-pinned Lean version before proposing a patch.
- For compiler/API hypotheses, use minimal compile probes and record exact signatures and exit codes.
- Do not suppress warnings/errors, remove assertions, weaken the aggregate scope, silently skip declarations, or replace failures with placeholders.

### Phase 2 — Challenge repair hypotheses

For each candidate repair record: causal explanation, exact source/API evidence, affected files, expected behavior, minimal reproduction, regression test, and risks. Reject any hypothesis that merely hides the diagnostic or reduces the intended scope.

For the mutable-counter incident, verify that the rename is consistent at:
- mutable declaration;
- every increment/assignment;
- summary serialization;
- tests or scripts that consume the summary field.

Do not change the external JSON field name `candidate_declarations` merely because the internal Lean variable is renamed.

### Phase 3 — Lean build and exporter behavior

Required commands are the commands used by the workflow, from `formal/lean`, under the pinned toolchain:

- `lake build IMIA.DependencyExport IMIA.Assurance.E14DependencyAuditFixture`
- `lake env lean IMIA/Assurance/E14DependencyExportSmoke.lean`
- `lake build IMIA`
- `lake env lean IMIA/E14RepositoryAudit.lean`

Verify all of the following:

- fixture theorem, axiom, quantified, and noncomputable declarations are emitted as expected;
- declaration name, type text, module, source range, selection range, dependencies, transitive dependencies, axiom list, and unresolved-dependency list are present and correct;
- aggregate enumeration is deterministic or its ordering contract is explicitly defined;
- each eligible candidate is either exported or explicitly classified under a reviewed exclusion policy;
- `candidate_declarations = exported_declarations + explicitly_excluded_declarations` under the actual schema semantics;
- no duplicate declaration identities;
- no unresolved dependencies hidden by formatting or serialization;
- source-range omissions are reported and handled by an explicit policy, not silently counted as successful coverage.

### Phase 4 — Scope and coverage semantics

The aggregate exporter currently identifies IMIA-origin declarations through Lean environment module metadata and excludes its own exporter and audit driver. Verify that this is the intended ownership rule.

Do not equate these different sets:
1. direct imports listed in `formal/lean/IMIA.lean`;
2. all modules loaded transitively by Lean;
3. modules that own IMIA declarations;
4. modules with at least one source-located declaration;
5. declarations that are eligible for this exporter.

The coverage checker must compare like with like. In particular, a direct imported module that contains no eligible declaration must not be misclassified as missing declaration coverage unless the contract explicitly requires such a module-level record. Likewise, the exporter must not claim repository-wide coverage from the aggregate import graph.

Review whether source-less environment declarations are expected (generated/internal/builtin declarations, imported compiled declarations, or metadata limitations). If any are excluded, the report must identify the exclusion category/count and rationale. If the intended policy requires zero omissions, a nonzero count is a hard failure.

### Phase 5 — Rust validation and inventory binding

Run the repository's focused Rust tests and the E14/E15 binaries. Required properties:

- strict JSON parse; reject malformed, truncated, trailing, duplicate-key, wrong-type, and missing-field inputs;
- reject empty/whitespace-only type strings;
- reject empty/duplicate declaration identities and inconsistent module/declaration associations;
- validate source ranges and selection ranges, including bounds and ordering;
- reject unresolved dependency references and inconsistent closure/axiom relationships;
- reject paths outside the allowed Lean source root, traversal, unsafe symlink resolution, and unexpected absolute paths according to the documented policy;
- bind inventory to the exact source tree/commit and declared digest algorithm;
- independently recompute file digests from source bytes;
- reject stale, substituted, incomplete, or mutated inventories;
- ensure every exported record's module and source range resolve to the corresponding inventory entry and source content;
- ensure E15 checks are not merely a call back into the E14 generator or reuse of its conclusions.

A passing Rust unit test does not prove that the actual workflow passed or that the inventory is independent.

### Phase 6 — E15 independence assessment

Document:
- E14 generator implementation and data inputs;
- E15 verifier implementation and data inputs;
- shared code, parsers, path-normalization functions, schemas, libraries, assumptions, and build artifacts;
- what E15 independently recomputes rather than trusts;
- how the verifier detects missing, extra, reordered, substituted, stale, or tampered source entries;
- the exact verifier command and result.

If the verifier shares a critical flawed implementation with the generator, record the common-mode limitation and BLOCK the independence claim until addressed.

### Phase 7 — Artifact and provenance verification

- Require both inventory and exporter output artifacts when downstream steps depend on them.
- Inspect artifact presence, nonzero size, parseability, schema, exact head/commit binding, and digest.
- Treat `if-no-files-found: warn` as insufficient for a mandatory artifact; the workflow should fail when required evidence is absent.
- Validate that provenance binds declaration identity, module, source range, source inventory entry, source digest, toolchain, and exact commit.
- Reject placeholder, empty, substituted, truncated, or cross-run artifacts.
- Preserve artifact digests and exact run/job references in the dossier.

### Phase 8 — Adversarial and fault-injection suite

Minimum mandatory cases:

| ID | Mutation/fault | Expected result |
|---|---|---|
| INV-001 | Rename a declaration but preserve record count | Identity comparison fails |
| INV-002 | Remove one declaration record | Coverage fails |
| INV-003 | Duplicate a declaration record | Uniqueness check fails |
| INV-004 | Replace declaration module | Module/provenance check fails |
| INV-005 | Remove or alter source range | Provenance check fails |
| INV-006 | Increment candidate count without adding record | Count consistency fails |
| INV-007 | Remove record but adjust count to conceal omission | Independent source/declaration comparison fails |
| INV-008 | Add source-less candidate | Explicit omission policy is exercised |
| INV-009 | Substitute inventory from another commit | Commit binding fails |
| INV-010 | Change source after inventory generation | Digest validation fails |
| INV-011 | Substitute artifact from another run | Run/head provenance fails |
| INV-012 | Corrupt JSON or add trailing bytes | Strict parser rejects |
| INV-013 | Duplicate JSON key | Strict parser rejects ambiguity |
| INV-014 | Insert path traversal or symlink escape | Path policy rejects |
| INV-015 | Add unresolved dependency | Closure validation fails |
| INV-016 | Alter axiom list while retaining dependency list | Axiom/closure consistency fails |
| INV-017 | Omit required artifact | Workflow fails, not warns |
| INV-018 | Skip E15/provenance step | Acceptance gate remains BLOCKED |
| INV-019 | Reuse successful result from prior head | Stale-evidence check rejects |
| INV-020 | Force timeout during inventory upload | State remains inconclusive/blocked; retry reconciles remote state |
| INV-021 | Run export twice under same pinned environment | Determinism policy is checked |
| INV-022 | Make E14 and E15 share a deliberately faulty helper | Independence audit detects common-mode dependency |
| INV-023 | Change root aggregate imports without exporter update | Scope coverage regression detects drift |
| INV-024 | Add a module with zero eligible declarations | Module/declaration-set semantics behave as specified |

Every case must map to an executable test or be explicitly marked as a manual control with an owner and approval. Do not claim that listing a case means it has been tested.

### Phase 9 — Exact-head CI and recovery

- Push only the approved repair to the PR branch using expected-head/blob SHA checks.
- Fetch the new PR head after each write.
- Query all required workflow runs for that exact head.
- Inspect jobs and steps; pending, skipped, cancelled, absent, timed out, or inaccessible jobs are not passes.
- On failure, retrieve the first causal log and return to Phase 1.
- On API timeout after a GitHub write, inspect remote branch state before retrying. Never blindly repeat a non-idempotent write.
- If the head changes during verification, invalidate all dependent results and re-run.
- Preserve all failed and successful attempts; never overwrite the incident history with only the final passing retry.

### Phase 10 — Independent reproduction

A reproducer who did not author the patch must:
- start from a clean checkout of the exact PR head;
- verify commit and clean working tree;
- independently install Lean 4.37.1 and resolve dependencies from the pinned manifest;
- run the same required Lean and Rust checks;
- regenerate inventory and exporter artifacts rather than reusing CI outputs;
- independently verify E15 and provenance;
- compare outputs and digests;
- report environment, commands, exit codes, logs, and deviations.

If clean reproduction is unavailable, disposition remains BLOCKED/REVALIDATE.

### Phase 11 — Human review and TECT-X

Human review must assess whether the declarations and their exported types correspond to the intended narrow specification. Pretty-printed Lean type text is not canonical serialization and does not by itself establish informal mathematical statement fidelity.

TECT-X rules:
- **ACCEPT** only the narrow, evidence-backed exporter/inventory behavior after every mandatory gate passes.
- **REJECT** malformed, contradictory, misattributed, tampered, or unsupported records/claims.
- **REVALIDATE** after any relevant source, toolchain, workflow, schema, inventory, or dependency change.
- **ESCALATE** unresolved common-mode verifier risk, source/claim mismatch, or conflicting independent reviews.
- **BLOCK** while any mandatory evidence is failed, missing, skipped, pending, stale, or unverifiable.

No automatic merge, release, theorem-truth, or broad mathematical capability claim is authorized by this process.

## Mandatory gate matrix

| Gate | Required evidence | Failure disposition |
|---|---|---|
| G0 | Exact PR/base/head/run/job baseline | BLOCK |
| G1 | Root cause reproduced from full logs | BLOCK |
| G2 | Pinned Lean build of exporter and fixture | BLOCK |
| G3 | Fixture output assertions pass | BLOCK |
| G4 | Aggregate enumeration and scope semantics pass | BLOCK |
| G5 | Closure, uniqueness, and omission policy pass | BLOCK |
| G6 | Rust positive/negative contract tests pass | BLOCK |
| G7 | Commit-bound source inventory generated and checked | BLOCK |
| G8 | E15 independent verification passes with independence analysis | BLOCK |
| G9 | E14 provenance validates every exported record | BLOCK |
| G10 | Required artifacts exist, parse, and match exact head | BLOCK |
| G11 | Mandatory adversarial cases executed or approved manual controls | BLOCK |
| G12 | All required CI jobs pass on one exact head | REVALIDATE |
| G13 | Clean independent reproduction succeeds | BLOCK |
| G14 | Human review and claim/evidence dossier recorded | BLOCK |

Acceptance is conjunctive:

`ACCEPT = G2 ∧ G3 ∧ G4 ∧ G5 ∧ G6 ∧ G7 ∧ G8 ∧ G9 ∧ G10 ∧ G11 ∧ G12 ∧ G13 ∧ G14`

Unknown is not true. Averages and agent consensus cannot override a failed gate.

## Event record contract

Each event record should include:
- stable event ID and type;
- repository, PR, exact head SHA, workflow/run/job/step;
- severity and observed state transition;
- trigger and first causal diagnostic;
- responsible handler and bounded action;
- evidence references and artifact digests where actually computed;
- verification result: PASS/FAIL/INCONCLUSIVE/NOT_RUN;
- recovery action and superseded event reference;
- TECT-X disposition.

Records are append-only by policy; corrections supersede prior records. Do not claim cryptographic immutability unless a corresponding integrity mechanism is implemented and verified.

## Operationalization backlog

| ID | Deliverable | Status at process creation |
|---|---|---|
| AG-01 | PR-specific agent role/task contracts | Specified in this document |
| AG-02 | Typed machine-readable event registry for INV-001…INV-024 | Pending implementation |
| AG-03 | Event-to-test traceability enforcement in CI | Pending |
| AG-04 | Deterministic orchestration/state-machine runtime | Not demonstrated |
| AG-05 | Least-privilege isolated worker execution | Not demonstrated |
| AG-06 | Authenticated worker receipts and replay protection | Not demonstrated |
| AG-07 | Append-only event/evidence ledger | Policy specified; runtime pending |
| AG-08 | Evidence dependency graph and stale-evidence invalidation | Policy specified; runtime pending |
| AG-09 | Safe conditional writes and crash recovery | Policy specified; end-to-end test pending |
| AG-10 | Independent clean-checkout reproducer | Required; pending |
| AG-11 | Machine-generated evidence dossier | Pending |
| AG-12 | Human approval boundary | Required; approval pending |

## Current status and roadmap

The status snapshot below is historical at the time this process was authored. It must be refreshed from GitHub before decisions:

- PR #1177: open, draft, not merged.
- Head: `9e9742a99a2ab5b84d3b2b1f66a1e1b52cc1c095`.
- E14 run `52814489618`, job `163484304823`: checkout and pinned Lean setup passed; imported-module build was in progress; all downstream E14/E15 stages were pending.
- The counter rename is committed but not yet verified by completed exact-head CI.
- Independent reproduction and human review are not established.

| Roadmap milestone | Status |
|---|---|
| E0 — Rust engineering controller | Existing; broader audit pending |
| E1 — Agent roles and TECT-X | PR-specific process specified |
| E2 — Scenario/event registry | 24 PR-specific adversarial cases specified; machine registry pending |
| E3 — Isolated worker runtime | Not demonstrated |
| E4 — Authenticated worker receipts | Not demonstrated |
| E5 — Artifact provenance | Partial; PR #1177 validation pending |
| E6 — Durable scheduling/recovery | Policy specified; end-to-end proof pending |
| E7 — Adversarial coordination | Test plan specified; execution pending |
| E8 — Independent reproduction | Pending |
| E9 — Formal verification | Partial; no new proof claimed |
| E10 — Acceptance dossier | Requirements specified; generator/review pending |

**Initial TECT-X disposition: BLOCKED / REVALIDATE.** This file is a concrete PR-specific operating procedure, not evidence that the autonomous runtime described in the backlog already exists or that PR #1177 has passed.


## Executable control increment — event registry v1

The first executable control slice is now committed alongside this process:

- `docs/E14_AGENTIC_EVENTUALITY_REGISTRY.json` defines 24 stable event contracts (INV-001…INV-024), each with trigger, responsible logical handler, expected response, recovery, severity, TECT-X disposition, implementation status, execution status, test mapping, and evidence requirements.
- `tools/validate_e14_agentic_event_registry.py` validates exact registry membership, required fields, legal states/dispositions, repository-confined test mappings, and evidence requirements. A scenario cannot be marked PASS unless it is marked IMPLEMENTED and carries a full commit SHA, command, zero exit code, and evidence URI.
- `tests/test_e14_agentic_event_registry.py` exercises registry completeness and fail-closed mutation cases.
- The E14 workflow runs the validator and standard-library unittest suite before installing Lean or executing the exporter stages.

**Important scope boundary:** this makes the event *contracts and registry integrity checks* executable. It does not yet implement 24 event-specific runtime handlers, autonomous worker spawning, isolated execution, authenticated worker identities, durable event storage, automatic GitHub repair, or independent reproduction. All 24 event contracts are deliberately marked `SPECIFIED_NOT_IMPLEMENTED` and `NOT_RUN`; registry validation is not event-handler coverage.

### Updated implementation backlog

| ID | Deliverable | Status |
|---|---|---|
| AG-01 | PR-specific agent role/task contracts | Specified |
| AG-02 | Machine-readable 24-event registry | Implemented; validator/test evidence pending exact-head CI |
| AG-03 | Event registry structural validation and CI gate | Implemented; exact-head CI pending |
| AG-04 | Event-specific runtime handlers and test traceability | Pending |
| AG-05 | Deterministic orchestration/state-machine runtime | Not demonstrated |
| AG-06 | Least-privilege isolated worker execution | Not demonstrated |
| AG-07 | Authenticated worker receipts and replay protection | Not demonstrated |
| AG-08 | Append-only event/evidence ledger | Policy specified; runtime pending |
| AG-09 | Evidence dependency graph and stale-evidence invalidation | Policy specified; runtime pending |
| AG-10 | Safe conditional GitHub writes and crash recovery | Policy specified; end-to-end test pending |
| AG-11 | Independent clean-checkout reproducer | Required; pending |
| AG-12 | Machine-generated evidence dossier and human approval boundary | Requirements specified; implementation/review pending |

This increment is a genuine improvement over prose-only specification, but it is not a basis for upgrading the overall process to 10/10 until the runtime, event handlers, independent reproduction, and governance enforcement are implemented and evidenced.


## 14. Existing Rust controller integration

The E14 taxonomy overlay is not a second event authority. The repository's
`research/p-vs-np/eventuality/UNIVERSAL_EVENTUALITY_REGISTRY.json`,
`assurance::registry`, `ResearchEventStore`, `CampaignEvidenceRegistry`,
TECT-X, and `tools/imia-engineering-agent` remain authoritative in their
respective domains.

The Rust engineering-agent adds two bounded operations for this E14 slice:

- `e14-taxonomy-audit`: structurally checks the 160 EV identifiers, the
  non-authoritative overlay marker, canonical registry integrity, and graph
  node/edge references. It does not map EV IDs to canonical E IDs or establish
  runtime handler coverage.
- `record-event`: appends an observed EV occurrence to the existing task
  journal. The occurrence is bound to the current Git HEAD, run identifier,
  trigger and input digest. A deterministic occurrence identity rejects exact
  duplicate submissions under the journal append lock.

The recorded actor field is explicitly `UNAUTHENTICATED_CALLER`; this command
does not authenticate a worker, dispatch an event-specific handler, execute
recovery, or authorize a TECT-X transition. Its handler result remains
`NOT_RUN`. Detection observations are distinct from handler execution and
from the canonical six-dimensional coverage statuses.

Example after creating a task with `init-task`:

```bash
imia-engineering-agent e14-taxonomy-audit .
imia-engineering-agent record-event . TASK_ID EV-001 RUN_ID "repository baseline observed" INPUT_SHA256 DETECTED
```

The event journal is the existing task evidence journal, not a new E14 store.
Its local hash chain detects accidental inconsistency; it is not an external
signature, authenticated identity, or tamper-proof archive against a
privileged writer.
