# E14 Agentic Repair Process — PR #1175

## Mission

Repair PR #1175's Lean dependency exporter on the repository-pinned Lean 4.37.1 toolchain. The immediate blocker is GitHub Actions run `52805811633`, job `163454622179`. The process must continue through exporter execution, source inventory generation, E15 independent inventory verification, and Rust provenance validation. A compiler fix alone is not acceptance.

## Verified incident record

- PR: #1175, `feat/e14-export-exact-declaration-types`
- PR head at investigation: `0b4f5a661f742f9c616408eda7060195fc4dd17b`
- Failed workflow: `52805811633`
- Failed job: `163454622179`, `e14-exporter-smoke`
- Toolchain: `leanprover/lean4:v4.37.1`
- Build target: `IMIA.DependencyExport`
- Fixture target: `IMIA.Assurance.E14DependencyAuditFixture`

The fixture target built. The exporter failed at `formal/lean/IMIA/DependencyExport.lean:65` with `Unknown identifier ppExpr`. The later `declarationType.toString` error is a type-inference consequence. The exporter closure regression, source inventory generation, E15 inventory verification, and declaration provenance validation were skipped. Artifact upload steps ran but reported that their expected files did not exist.

The previous edit changed `liftTermElabM none do` to `liftTermElabM do`. That removed the earlier argument-shape error but did not resolve the missing `ppExpr` identifier. The prior repair is therefore incomplete.

## Agent roles

These are logical responsibilities in the workflow. They are not a claim that separate autonomous agents or isolated workers are already deployed.

1. **Coordinator / scope controller** — pins PR, base, head, toolchain, workflow run, job and acceptance criteria; prevents unrelated changes.
2. **Failure investigator** — retrieves full logs and classifies the earliest causal compiler diagnostic, not downstream cascades.
3. **Lean API researcher** — checks the exact Lean 4.37.1 source/API and local package environment; records fully qualified names and exact monadic types.
4. **Hypothesis challenger** — independently evaluates candidate explanations and rejects unsupported API guesses.
5. **Implementation worker** — makes the smallest compatible change after API resolution.
6. **Regression engineer** — adds positive and negative Lean/Rust tests and checks exporter output.
7. **Provenance verifier** — validates exact commit, source inventory, E15 verification, declaration/module/range/digest linkage.
8. **Adversarial reviewer** — tests missing/empty types, malformed records, unresolved dependencies, duplicate declarations, wrong modules, stale inventory, and altered source.
9. **Evidence curator** — records immutable run/job/commit references, logs, artifacts and exact results.
10. **TECT-X governance controller** — blocks promotion if any required workflow is pending, skipped, stale, failed, or unverified.

## Mandatory execution protocol

### Phase 0 — Freeze the evidence baseline

- Fetch PR metadata and record current head SHA and base SHA.
- Fetch the failed run's jobs and exact job logs.
- Confirm the workflow checked out the PR merge commit and identify the corresponding PR head.
- Record the exact toolchain from `formal/lean/lean-toolchain`.
- Do not diagnose from a screenshot or a summary when logs are available.

### Phase 1 — Root-cause diagnosis

- Identify the earliest compiler error. Treat later unknown-type and field-notation errors as cascades unless independently demonstrated otherwise.
- Inspect the full imports and namespace context in `formal/lean/IMIA/DependencyExport.lean`.
- Resolve the exact Lean 4.37.1 API for expression pretty-printing. In a minimal scratch module under the pinned toolchain, inspect candidate declarations with `#check` and `#print`; confirm their namespace, arguments, result type, and monad.
- Check whether the intended operation is `Lean.PrettyPrinter.ppExpr` or another version-specific API. Do not assume an unqualified identifier exists.
- Confirm whether the action must run in `MetaM`, `TermElabM`, or another monad and use only the required lift.
- Preserve pretty-printer options and relevant namespace/open-declaration context if the API requires them.
- Do not replace pretty printing with `Expr.toString`, raw internal expression serialization, or a guessed fallback without explicitly revising the export contract and tests.

### Phase 2 — Compare repair hypotheses

For each candidate:
- State the exact Lean declaration/API and its signature.
- Identify required imports and monad.
- Explain why the current source fails.
- Define a minimal compile probe.
- Define expected output for `fixtureTheorem` and `fixtureNoncomputable`.
- Identify formatting stability and semantic limitations.
- Reject candidates that compile only on a different Lean version.

Choose the smallest hypothesis that compiles under Lean 4.37.1 and preserves the exporter contract.

### Phase 3 — Implement narrowly

- Change only the exporter/API invocation and directly necessary imports or context.
- Preserve the JSON schema, declaration identity, module, source ranges, dependency closure, axiom list and unresolved-dependency behavior.
- Keep Rust validation fail-closed.
- Do not weaken the smoke test to accommodate a broken exporter.
- Do not silently change pretty-printed type output into a weaker representation.

### Phase 4 — Regression and negative testing

Required Lean checks:
- Build `IMIA.DependencyExport`.
- Build `IMIA.Assurance.E14DependencyAuditFixture`.
- Run `IMIA/Assurance/E14DependencyExportSmoke.lean`.
- Confirm the theorem's type is emitted and exactly matches the expected fixture proposition.
- Confirm the noncomputable declaration is emitted.
- Confirm axiom and unresolved-dependency fields remain correct.
- Confirm source ranges and module names are populated.

Required Rust checks:
- Accept valid non-empty type.
- Reject missing type.
- Reject empty/whitespace-only type.
- Reject malformed JSON and missing required fields.
- Reject unresolved dependencies, duplicate declarations and inconsistent closure/axiom data.
- Reject a declaration whose module is absent from the source inventory.
- Reject stale or wrong-commit inventory provenance.

### Phase 5 — Complete the workflow chain

The following steps must execute, not be skipped:
1. Lean exporter and fixture build.
2. Exporter closure regression.
3. Commit-bound source inventory generation.
4. E15 independent source inventory verification.
5. E14 declaration provenance validation against that inventory.
6. Upload and inspect the expected artifacts.

A missing artifact is a failed evidence-production step, not a harmless warning when the artifact is required for acceptance.

### Phase 6 — Adversarial verification

- Mutate exported type text and verify expected validation behavior.
- Remove or empty the type field.
- Alter source after inventory generation.
- Substitute an inventory from another commit.
- Alter declaration/module association.
- Add unresolved dependencies and duplicate declaration records.
- Confirm every negative case fails closed.
- Run the relevant tests more than once if nondeterminism is suspected; retain all results.

### Phase 7 — Exact-head CI and independent reproduction

- Push the repair to the PR branch.
- Fetch the new PR head SHA after each commit.
- Verify workflow runs correspond to that exact head/merge candidate.
- Inspect every required job; do not count skipped, cancelled, pending, stale or missing jobs as passes.
- Reproduce the Lean build and smoke test in a clean environment using the pinned toolchain and lockfile.
- Record environment, command, exit status, logs and artifact digests.
- Independent reproduction must not merely reuse the same CI result or claim independence while sharing all failure-prone components.

### Phase 8 — TECT-X governance

- **ACCEPT** only the narrow exporter behavior demonstrated by the evidence.
- **REVALIDATE** after any source, toolchain, dependency, schema or workflow change.
- **REJECT** invalid or contradictory exporter records.
- **ESCALATE** unresolved API ambiguity, provenance conflict or source/claim mismatch.
- **BLOCK** promotion while required jobs are failed, skipped, pending, stale, or unavailable.

Human review remains required for whether the Lean proposition faithfully encodes the intended informal mathematical claim. Exported pretty-print text is not canonical cross-version serialization and is not itself proof of informal-claim fidelity.

## Acceptance gates

| Gate | Required evidence | Failure disposition |
|---|---|---|
| G0 Exact baseline | PR/base/head/run/job/toolchain | BLOCK |
| G1 Lean API diagnosis | Pinned-version signature and compile probe | BLOCK |
| G2 Exporter build | Both Lean targets pass | BLOCK |
| G3 Output regression | Expected proposition and metadata emitted | BLOCK |
| G4 Rust validation | Positive and negative tests pass | BLOCK |
| G5 Source inventory | Commit-bound inventory generated | BLOCK |
| G6 E15 verification | Independent inventory verifier passes | BLOCK |
| G7 Provenance | E14 records bind to verified inventory | BLOCK |
| G8 Adversarial suite | Required negative cases fail closed | BLOCK |
| G9 Exact-head CI | All required checks complete successfully on current head | REVALIDATE |
| G10 Independent reproduction | Clean pinned-toolchain reproduction | BLOCK |
| G11 Governance | Human review and evidence-scoped TECT-X disposition | BLOCK |

## Eventuality coverage

Track at minimum: unknown Lean API identifier; monad mismatch; missing import; namespace mismatch; Lean version drift; pretty-printer option drift; type output empty; output changes across versions; fixture compiles but exporter fails; exporter succeeds but omits records; unresolved dependency; malformed JSON; stale inventory; source mutation after hashing; wrong commit binding; missing artifact; skipped downstream workflow; Rust validator false acceptance; independent verifier disagreement; and human statement/claim mismatch.

Every event needs a stable ID, trigger, handler, expected state, evidence record, test mapping, recovery/safe terminal behavior, and TECT-X disposition.

## Honest capability boundary

This document defines an agentic workflow and role decomposition. It does not establish that independent autonomous workers, OS-isolated execution, authenticated worker identities, automatic GitHub repair, or autonomous merge authority are deployed. The repository's existing controller and CI must be inspected before claiming any of those capabilities.

## Current disposition

**REVALIDATE / BLOCKED.** The latest inspected job failed at `ppExpr`; the previous `liftTermElabM` edit did not complete the repair. No merge is authorized by this runbook.
