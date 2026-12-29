# Module 12 application — R25-12 PR #1035

**Repository:** tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture
**PR:** https://github.com/tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture/pull/1035
**Workstream:** R25-12 terminal empty-clause adjudication
**Governance:** IN_PROGRESS — exact-head CI and artifact review outstanding

## Observed failure and correction

The initial R25-12 change rejected all semantic records after an accepted empty clause. Exact-head hosted evidence showed the resulting disagreement: Rust rejected synthetic-trailing-record-after-empty, while C++17 and pinned DRAT-trim accepted it. The repository's existing E18 profile already documents that the byte checkers stop semantic evaluation at the first empty clause. The strict parser change was therefore reverted rather than changing the declared profile without evidence.

The Rust formatting failure was also corrected. The initial hosted run showed the regression assertion needed rustfmt wrapping; it did not show a Rust compile or semantic-test failure because the workflow stopped at cargo fmt -- --check.

## Six-dimensional Module 12 coverage

| Dimension | R25-12 state | Required control |
|---|---|---|
| Detection | Present at terminal-empty parser boundary | Preserve exact source/proof bytes and line/token position |
| Classification | Typed adjudicator has prefix, terminal, complete, and inconclusive states | Suffix-bearing trace must not be promoted to complete refutation |
| Handling | Fail-closed promotion boundary specified | Block downstream dispatch while outcome is inconclusive |
| Evidence persistence | Not established by this PR | Bind raw bytes, digests, checker identity, exit status, and artifact manifest |
| Recovery | Not established by this PR | Preserve original run; retries are linked new attempts |
| Governance | IN_PROGRESS | No TECT-X promotion or module completion without exact-head evidence and review |

## Registry boundary

This work concerns DRAT proof records, not DIMACS input-integrity events E001–E020. No E001–E020 identifier is assigned by analogy. Until the canonical E001–E160 registry supplies an exact mapping, the condition is UNCLASSIFIED; unknown or unmapped candidates must not dispatch to a handler.

The Rust CNF eventuality classifier emits candidate observations only. Its existing Python ingestion bridge persists assessment envelopes to ResearchEventStore, while CampaignEvidenceRegistry resolution and TECT-X state transitions remain separate, explicitly authorized steps. This PR does not claim to complete that durable lifecycle.

## Exact-head evidence gates

1. Rust formatting, all-target tests, and Clippy.
2. C++17 strict build, self-test, and sanitizer checks.
3. E17/E18/E24 evidence must preserve all three checker observations and exact modes; disagreements must remain visible and cannot be majority-voted.
4. Lean model checks and independent fresh-runner reproduction.
5. Inspect artifact manifests, raw output, digests, target SHA, and workflow run/attempt identity.

A successful finite test suite does not prove unrestricted DRAT soundness, a parser-to-Lean refinement theorem, or P = NP / P != NP.


## Follow-up integration status

The follow-up branch `feat/r25-12-integrated-drat-adjudication` adds an executable parser-boundary trace and routes it through the typed adjudicator. Implementation snapshot: `5e103a254809f76f53abe028ddbaa619d2fd64c2`.

| Dimension | Follow-up status | Evidence boundary |
|---|---|---|
| Detection | IMPLEMENTED; tests authored | Counts non-comment tokens after the first accepted empty-clause boundary without evaluating them |
| Classification | IMPLEMENTED; tests authored | Clean terminal boundary vs unexamined suffix is represented by distinct typed interpretation states |
| Handling | IMPLEMENTED; tests authored | Suffix-bearing report is INCONCLUSIVE; defense-in-depth prevents complete-refutation promotion |
| Evidence persistence | NOT IMPLEMENTED | Report is returned/serialized; no durable event-store write or append-only lifecycle is added |
| Recovery | NOT IMPLEMENTED | No retry lineage, restart replay, or recovery controller is added |
| Governance | PARTIAL / PENDING | Typed outcome is emitted; no CampaignEvidenceRegistry registration or TECT-X authorization is performed |

The new API is additive: `verify_drat` retains its established low-level bounded semantics. The `verify-drat-adjudicated` CLI is the explicit assurance path. Its exit code 0 denotes `ValidCompleteRefutation`; exit code 2 denotes a checker-accepted result that is not eligible for complete-refutation promotion.

Exact-head rustfmt, all-target tests, Clippy, CLI integration, full CI, and independent reproduction remain pending. No coverage dimension is marked PASS until its executable test and required evidence are inspected. This follow-up does not establish durable event lifecycle completion or Module 12 completion.


## Follow-up repair cycle — formatter and lint evidence

**Observed test target:** PR merge ref `1537cc602758f572daf0e6d1a55da900b7e77a5f`, incorporating source head `bf560153e140bfe8cfeef52b9b616939eece2a89`.

- Rust CNF run `52435633265` failed at `cargo fmt -- --check`. The log identified the exact rustfmt change in `main.rs`: the `Ok(if ...)` expression must be wrapped as `Ok( if ... , )`. The earlier formatting edits did not fix this actual remaining diff.
- Universal Eventuality Registry run `52435633230`: the `registry-contract` job passed catalog validation and the ResearchEventStore ingest bridge. The `rust-assurance` job compiled and passed its unit tests and event-store smoke test, then Clippy failed because `terminal_empty_boundary` enumerated proof lines but did not use the line index.
- Lean-to-Rust fixture bridge run `52435633297` stopped at the same Rust formatting command; the log does not show a Lean fixture semantic mismatch.
- E19 independent reproduction run `52435633180` passed all reported steps, including clean hosted-runner builds, E17/E18 corpus reproduction, adversarial validator self-test, evidence-manifest validation, and evidence upload. Its scope is E17/E18 reproduction, not the full PR lifecycle.
- C++17 differential run `52435633217` passed strict build, adversarial fixtures, Rust differential comparison, pinned DRAT-trim comparison, and sanitizer tests.

**Corrections pushed after those observations:**
- Commit `2847c5105d2d465a44393d8cc5f8d75ded51cf92` applies the exact rustfmt layout to `main.rs`.
- Commit `706917e9c202a862d4f2740fe74d95726b5df179` removes the unused line enumeration in `drat.rs`, resolving the observed Clippy diagnostic.

**Current source head at this record:** `706917e9c202a862d4f2740fe74d95726b5df179`. New exact-head workflows were not yet visible at the time of this record. The two corrections are IMPLEMENTED; their post-repair exact-head formatting, tests, Clippy, Lean bridge, registry workflow, and independent reproduction remain PENDING.

No source-level cause is assigned to the workflow-level failures of `ci.yml` and `curriculum-evidence.yml`; their jobs endpoints exposed no jobs. Module 12 remains IN PROGRESS and the PR remains draft.
