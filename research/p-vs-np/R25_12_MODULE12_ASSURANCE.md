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
