# R25-12 — Terminal Empty-Clause Semantics

**Track:** DRAT Semantic Conformance and Independent Adjudication  
**Status:** implementation merged; exact-PR-head hosted verification passed; artifact download inspection and parser-to-adjudicator refinement remain open  
**Bases audited:** `main` at `0104babb1b40872af47d5c21a7244b9ace0530c5`; earlier profile adjudication at `0d637090c34d4095b697f9ec530bdb697d823e18`

## 1. Objective

Make proof completion an explicit semantic condition, independent of whether the records parsed so far form a valid DRAT derivation. A valid prefix is not an UNSAT certificate. A terminal empty-clause record is necessary for this repository's bounded complete-refutation profile, but it is not sufficient unless every preceding operation is valid and the typed adjudicator can establish the completion boundary.

This work does not establish unrestricted DRAT compatibility or any P-versus-NP result.

## 2. Baseline inspection and defect

At the original audited baseline, the Rust verifier in `rust/imia-cnf/src/drat.rs`:

- parses and checks additions/deletions in sequence;
- sets `final_empty` when an accepted empty clause is added;
- stops its token loop when `final_empty` becomes true;
- returns a verified-UNSAT report without checking whether non-comment proof tokens remain after that empty clause.

Consequently, a valid empty-clause derivation followed by additional proof records could be accepted with the suffix silently ignored. This is a completion-boundary ambiguity, not evidence that the earlier derivation is invalid.

The separate `drat_adjudication.rs` state model already distinguishes `ValidDerivationPrefix` from `ValidCompleteRefutation` and treats post-terminal records as inconclusive pending an explicit profile rule. That model is not yet a byte-parser refinement proof and does not close the parser behavior above.

## 3. Required completion contract

For the bounded text-DRAT profile under test:

1. Every proof operation before completion must parse and satisfy its applicable DRAT rule.
2. A valid proof that ends without an accepted empty-clause addition is a valid prefix, never a complete UNSAT refutation.
3. A complete refutation requires an accepted empty-clause addition.
4. The empty-clause addition must be the final semantic proof record under the declared profile. Whitespace and whole-line comments after it do not count as semantic records.
5. Any additional semantic token after the terminal empty clause is rejected as a completion-boundary violation; it is not silently ignored.
6. An empty clause that is syntactically present but fails RUP/RAT is an invalid derivation, not a complete refutation.
7. Parser errors, unsupported features, checker crashes, timeouts, and missing results remain distinct from mathematical rejection.

The rule in item 4 is a proposed bounded-profile rule and must be checked against the pinned reference in the same documented mode before it is described as general DRAT behavior.

## 4. Required fixture matrix

| Fixture | Expected bounded-profile classification | Purpose |
|---|---|---|
| Empty proof on a satisfiable source | Valid prefix / incomplete | No completion marker |
| Valid non-empty RUP/RAT additions, no empty clause | Valid prefix / incomplete | Derivation validity is not refutation completion |
| Valid refutation ending in empty clause | Complete refutation | Positive control |
| Invalid addition followed by empty clause | Invalid derivation | Empty clause cannot repair an earlier invalid step |
| Empty clause not RUP/RAT | Invalid derivation | Terminal token alone is insufficient |
| Valid empty clause followed by another semantic record | Completion-boundary rejection | No silent suffix truncation |
| Valid empty clause followed by whitespace/comments only | Complete refutation | Non-semantic suffix allowed |
| Truncated record before empty clause | Invalid syntax or incomplete parse, per parser stage | Syntax is separate from proof validity |
| Timeout/crash during checking | Inconclusive | Execution is not a semantic verdict |

## 5. Implementation requirements

- Preserve the public Rust API unless an additive typed API is necessary and explicitly reviewed.
- Do not change RUP/RAT acceptance rules as part of this completion-only repair.
- Reject any unconsumed semantic tokens after the terminal empty clause; retain line-aware diagnostics.
- Add regression tests for both allowed comment/whitespace suffixes and rejected semantic suffixes.
- Add tests proving invalid earlier additions cannot be promoted by a later empty clause.
- Keep `drat_adjudication` typed states aligned with the parser's observable outcomes; do not fabricate a valid-prefix result from an unparsed or partially evaluated record stream.
- Add C++17 differential fixtures and pinned DRAT-trim observations with exact checker modes recorded.
- Preserve raw bytes, exit codes, tool identities, fixture hashes, and digests in the evidence artifact.

## 6. Formal boundary

A Lean model should define derivation-prefix validity and completion as separate predicates. Prove only the model-level implication:

`CompleteRefutation(trace) -> HasTerminalEmptyClause(trace)`

and a prefix/non-completion result under an explicit no-terminal-empty assumption.

Do not claim that this proves the Rust byte parser implements the Lean model. That requires a separate byte-to-model refinement proof (R25-16). Do not treat a finite fixture corpus as a proof of unrestricted checker soundness.

## 7. Acceptance gates

- Rust formatting, all-target tests, and Clippy pass on the exact PR head.
- Positive and negative fixture pairs pass.
- C++17 and pinned-reference observations are retained with mode identity; disagreements remain unresolved rather than majority-voted.
- Evidence validator checks exact bytes, fixture identity, raw output, and status derivation.
- Lean model builds with no new axioms or admitted proofs; assumptions are stated.
- Current-head hosted artifacts are independently inspected.
- R25-12 remains IN PROGRESS until every applicable gate is met.

## 8. Implementation update

The Rust implementation now continues examining the semantic token stream after accepting the empty clause. If another semantic token remains, it returns a line-aware completion-boundary error under this repository's bounded text-DRAT profile. Whole-line comments and whitespace are removed by the existing tokenizer and remain permitted after completion.

Regression tests cover:
- a valid addition after the empty clause;
- a deletion record after the empty clause;
- a malformed semantic suffix after the empty clause;
- a second record on the same physical line;
- comments and whitespace after completion.

This is a deliberately strict profile rule. It must not be represented as generic DRAT behavior: upstream DRAT-trim documentation describes records after the empty clause as redundant/ignored. Differential testing must record the profile divergence rather than treating it as checker disagreement without mode context.

The first exact-head run exposed an assurance-harness defect rather than a Rust unit-test failure: the generic three-way differential treated the intentionally stricter Rust completion profile as if it had to agree with the upstream DRAT-trim behavior. The pinned reference and C++ checker accept a semantic suffix after the empty clause; Rust rejects it by profile design. The differential and profile corpus now encode this as an explicit per-checker expected divergence instead of suppressing it or calling it checker equivalence. A fresh exact-head run is required to validate the harness repair.

The next exact-head run exposed a second, concrete harness implementation defect: `reference_differential.py` referenced `expected_by_checker` before defining it. This caused both the pinned-reference differential and the E19 reproduction step to terminate before producing their intended evidence; the E19 failure was therefore not an independent checker disagreement. The script now derives a per-checker expectation map for both shared expectations and explicitly divergent cases, and compares each observed verdict against that map. The failed run and missing artifact are retained as negative evidence; the corrected script requires a new exact-head hosted run and artifact inspection before acceptance. A source audit then found the downstream E19 evidence validator still required the v2 schema and universal three-way agreement, which would reject a valid v3 artifact even after the NameError was fixed. The validator now requires the v3 per-checker expectation map, checks actual verdicts against each checker contract, recomputes actual agreement, and validates the divergence classification. Its adversarial self-test now includes a positive documented-divergence fixture, while retaining mutation checks. Fresh exact-head execution is still required.

## 9. Known baseline limitation

The baseline parser defect is now addressed in the Rust implementation on this branch, with regression tests for semantic suffix rejection and permitted comment/whitespace suffixes. The exact-head hosted test, formatting, Clippy, independent differential checks, and artifact review remain pending. R25-12 therefore remains IN PROGRESS.


## Subsequent exact-head retry — E22 fuzz oracle

The E19 reproduction at `42296e4e9ed357914e59f030e516133c1ee045ca` completed independent Rust, C++17, and pinned DRAT-trim builds, then passed E17 (8 cases) and E18 (15 cases). It failed in E22: 23 of 192 seeded cases were counted as disagreements. Inspection established the failure was in the fuzz oracle, not yet evidence of a checker defect: the generator applied one expected verdict to all three checkers for semantic records following the terminal empty clause, contrary to the documented bounded Rust profile.

The E22 generator now emits explicit per-checker expectations and a comparison classification. The deterministic regression suite covers both semantic post-terminal suffixes (Rust rejects; C++17 and DRAT-trim accept) and a trailing whole-line comment (all accept). A follow-up source review also corrected the comment fixture's newline encoding so the test examines a real newline rather than a literal backslash-n sequence.

Commits:
- `aa9d67c3d079efec2b598a082effe8d57357aacd` — per-checker E22 oracle.
- `9fc1a9cfc3944bfc455b3b63b08e1df0bf618972` — E22 regression tests.
- `f88af34745b2eddca81c727f12a83c9fffd10a30` — deterministic semantic-suffix test.
- `f7aed51a1dad015bb2ee466222e1dda08c2da1a0` — E22 failure record.
- `e3a28dc4e505aba4be49d52564b4577696aec112` — comment fixture newline correction.

The prior 23/192 failure remains retained. Exact-head E19 rerun, C++17 workflow, E22 artifact validation, SHA-256 manifest review, and independent reproduction are still pending. No acceptance or curriculum-completion status is implied.

## E22 validator coverage repair

A source audit of the E19 reproduction workflow found that E22 generated and hashed its 192-case evidence artifact, but the downstream evidence validator did not accept or inspect that artifact. Thus the per-checker expectation repair could not be independently enforced by the final evidence-validation step. This was a validation-coverage gap, not evidence that the E22 generator or any checker had failed.

The validator now accepts `--e22` and checks the exact seed and six declared families, 192-case count, 32 cases per family, ordered unique case identities, pinned reference commit, SHA-256 input digests, per-checker expected and observed verdicts, detailed-result consistency, shared-versus-divergent classification, and agreement flags. Adversarial self-tests include tampered per-checker verdict and divergence classification cases. All three E19 validator invocations now pass the E22 artifact, including both manifest validation passes.

Commits:
- `9ebc4bed3ffdec05f56e44faf0fc6b2264f0649d` — E22 validator implementation and CLI.
- `25fa3b6e118c4783910a3cd1f2d9ef89e85e3c94` — E22 adversarial self-test cases.
- `9cd296c9127b5b8f6b01320a22af84b66e53a2aa` — E19 workflow passes E22 evidence to all validator invocations.
- `e97c6ae86479ad6d954bef9bc3b7b98f07bc9b99` — self-test import-order correction.

The repair is source-reviewed but not yet executed on a hosted runner. Exact-head Python self-test, E22 generation, E19 reproduction, artifact/manifest review, Rust tests, C++17 checks, and independent reproduction remain pending.

The E22 validator additionally constrains expected verdict maps by fuzz family: valid-empty must be accepted by all checkers; negative families must be rejected by all; valid-trailing-record permits either all-checker acceptance for a whole-line comment or the documented Rust-versus-reference semantic-suffix divergence. This prevents a self-consistent but semantically incorrect expectation map from passing. Source commit: `6187ca0c05b8dcc6b27ee1e0f792fb0d1d0978e0`.

## Prior main-branch adjudication

The earlier R25-12 adjudication on `main` reverted strict rejection to preserve the then-declared E18 bounded profile after Rust disagreed with C++17 and pinned DRAT-trim on a valid suffix. This branch instead explicitly declares and tests the stricter Rust profile and records that divergence. The earlier observations do not establish unrestricted DRAT semantics or verify this branch.

## Integration boundary — not yet closed

The existing `drat_adjudication.rs` module is an abstract typed state model. Its unit tests show that a supplied `operation_count` containing operations after the terminal empty-clause index yields `Inconclusive`. The byte checker now rejects a semantic suffix under this branch's strict profile, but does not return a parsed suffix count or a typed adjudication input.

The abstract adjudicator's fail-closed rule is not automatically applied to the byte-checker result. A parser-to-adjudicator integration and its regression test remain separately reviewed work; the higher-level promotion guarantee remains a specified/model-tested property, not an implemented end-to-end guarantee. Evidence persistence, retry linkage, recovery, and TECT-X authorization are also outside this PR's implemented scope.

## Module 12 assurance interpretation

The parser's successful return is a low-level checker result, not by itself a TECT-X authorization or a durable event record. For this R25-12 case, the six dimensions are: detection — the strict byte checker rejects semantic suffixes; classification — typed adjudication can classify a supplied suffix-bearing trace as `Inconclusive`; handling — no downstream promotion or dispatch is permitted while inconclusive; evidence persistence — must be bound to the exact input/proof digests and run artifacts; recovery — preserve original bytes and create a linked retry rather than overwrite; governance — keep the state `IN_PROGRESS` until exact-head checks and independent artifact review are complete. These dimensions do not imply an integrated end-to-end control. No E001–E020 input-integrity ID is assigned to a DRAT proof-suffix condition without a canonical catalog mapping; it remains `UNCLASSIFIED` for registry dispatch purposes and must fail closed.


## 10. Additional E22 test-oracle correction — CRLF handling

The hosted E19 reproduction at commit `e5622cfb2ad862fe35d7c6c96ecde140b35961c4` reached the E22 unit tests and exposed a false-negative test assertion. The generator can emit CRLF line endings; the semantic-suffix test used an LF-only `endswith(b"c ignored tail\\n")` predicate. A CRLF-terminated comment was therefore misclassified as a semantic record, causing the test to demand Rust rejection even though the generated per-checker expectation correctly required acceptance.

The repository-wide M51 pytest run failed on the same test, so the two workflow failures are one shared test-oracle defect, not two independent implementation failures. The original failed run remains negative evidence.

Corrections:
- Commit `4766fe41265908c6109e2535e236d54b3e849251`: classify semantic suffixes by the generated comment token rather than a line-ending-specific suffix check.
- Commit `a5daccd70daf4bf7d86fa3b828a630abe5d9d804`: make the trailing-comment positive assertion CRLF-independent and correct its description.

The E19, M51, and related exact-head reruns at `a5daccd70daf4bf7d86fa3b828a630abe5d9d804` are pending. No passing status is inferred from queued workflows.


## 11. Exact-head verification and merge record

The CRLF-aware oracle correction was verified on PR head `c8682589fa5806c0ce88e5edb5dee27b837a835a`. PR #1034 was merged into `main` as merge commit `41f4eabef686164d95cac45537badadc87451c69`.

Hosted evidence on the exact PR head:

- **E19 fresh-hosted-runner reproduction — PASS.** Rust and C++17 checkers were independently built; the pinned DRAT-trim reference checkout was verified; E17 completed 8 cases with 0 failures; E18 completed 15 cases with 0 failures; E22 completed 192 seeded cases with 0 disagreements/failures; E23 completed 128 cases with 0 failures; E24 completed 9 adversarial proof-validation cases with 0 failures.
- **Evidence validation — PASS.** The validator self-test rejected 16 E17/E18/R25 mutations, 3 E23 mutations, and 4 manifest attacks. The generated reproduction summary reported `PASS` with no failures. SHA-256 manifest validation and all listed artifact digest checks completed successfully before upload.
- **C++17 differential and sanitizer workflow — PASS.** Strict-warning C++17 build, C++ unit/adversarial fixtures, Rust differential comparison, pinned DRAT-trim comparisons, profile corpus, Rust regression suite, and sanitizer fixtures all completed successfully.
- **M51 repository integration — PASS.** Targeted M51 equivalence tests and the full Python suite passed: 2,367 passed, 40 skipped, 30 subtests passed. Two non-fatal warnings were reported.
- **Registry/runtime assurance — PASS for its declared scope.** Canonical catalog validation reported 160 unique IDs E001–E160, ten TGA dimensions, and six coverage dimensions. Rust assurance compile, tests, Clippy, CNF input-integrity runtime, and ResearchEventStore CLI integration passed.
- **Lean identity obligation — PASS.** The workflow generated and checked the theorem using its pinned Lean toolchain.

### Remaining boundaries

The E19 runner validated the evidence and manifest before uploading the artifact; a separate post-upload download-and-inspect step is not established by these logs and remains an artifact-custody follow-up. The Lean identity obligation is not a byte-parser-to-Lean refinement proof. The abstract adjudicator is not yet wired end-to-end to the byte parser, and evidence persistence/retry/recovery/TECT-X authorization are not completed by this PR.

**R25-12 implementation and declared hosted gates are verified for the bounded text-DRAT profile.** This does not establish unrestricted DRAT compatibility, a formal refinement theorem, production-grade end-to-end assurance, or any P-versus-NP result. Module 12 remains **IN PROGRESS** until its wider lifecycle and governance obligations are implemented and independently verified.
