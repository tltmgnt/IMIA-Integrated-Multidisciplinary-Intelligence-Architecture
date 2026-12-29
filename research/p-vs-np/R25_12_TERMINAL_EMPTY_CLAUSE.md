# R25-12 — Terminal Empty-Clause Semantics

**Track:** DRAT Semantic Conformance and Independent Adjudication  
**Status:** parser-to-adjudicator integration implemented in follow-up; exact-head verification pending  
**Base audited:** `main` at `0d637090c34d4095b697f9ec530bdb697d823e18`

## 1. Objective

Make proof completion an explicit semantic condition, independent of whether the records parsed so far form a valid DRAT derivation. A valid prefix is not an UNSAT certificate. A terminal empty-clause record is necessary for this repository's bounded complete-refutation profile, but it is not sufficient unless every preceding operation is valid and the typed adjudicator can establish the completion boundary.

This work does not establish unrestricted DRAT compatibility or any P-versus-NP result.

## 2. Baseline inspection and defect

The Rust verifier in `rust/imia-cnf/src/drat.rs` currently:

- parses and checks additions/deletions in sequence;
- sets `final_empty` when an accepted empty clause is added;
- stops its token loop when `final_empty` becomes true;
- returns a verified-UNSAT report without checking whether non-comment proof tokens remain after that empty clause.

Consequently, a valid empty-clause derivation followed by additional proof records can currently be accepted with the suffix silently ignored. This is a completion-boundary ambiguity, not evidence that the earlier derivation is invalid.

The separate `drat_adjudication.rs` state model already distinguishes `ValidDerivationPrefix` from `ValidCompleteRefutation` and treats post-terminal records as inconclusive pending an explicit profile rule. That model is not yet a byte-parser refinement proof and does not close the parser behavior above.

## 3. Required completion contract

For the bounded text-DRAT profile under test:

1. Every proof operation before completion must parse and satisfy its applicable DRAT rule.
2. A valid proof that ends without an accepted empty-clause addition is a valid prefix, never a complete UNSAT refutation.
3. A complete refutation requires an accepted empty-clause addition.
4. The empty-clause addition must be the final semantic proof record under the declared profile. Whitespace and whole-line comments after it do not count as semantic records.
5. The byte-level bounded checker stops semantic evaluation at the first accepted empty clause. Suffix records are not evaluated by that checker. A higher-level adjudicator must not promote a trace to `ValidCompleteRefutation` unless the terminal empty clause is the final parsed operation. A suffix therefore remains `Inconclusive` until its profile treatment is resolved.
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
| Valid empty clause followed by another semantic record | Low-level checker stops at empty; typed adjudicator returns inconclusive when suffix remains | No complete-refutation promotion from an unexamined suffix |
| Valid empty clause followed by whitespace/comments only | Complete refutation | Non-semantic suffix allowed |
| Truncated record before empty clause | Invalid syntax or incomplete parse, per parser stage | Syntax is separate from proof validity |
| Timeout/crash during checking | Inconclusive | Execution is not a semantic verdict |

## 5. Implementation requirements

- Preserve the public Rust API unless an additive typed API is necessary and explicitly reviewed.
- Do not change RUP/RAT acceptance rules as part of this completion-only repair.
- Preserve the established bounded byte-checker behavior: stop at the accepted empty clause without evaluating later tokens. Do not infer that the suffix is valid. Require the typed adjudicator to see the complete parsed operation count and block complete-refutation promotion when operations follow the terminal empty clause.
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

## 8. Known baseline limitation

The initial R25-12 hypothesis treated ignored suffix records as a parser defect. Exact-head three-way evidence falsified the proposed repair: Rust rejected a valid suffix while C++17 and pinned DRAT-trim accepted it. The strict rejection was therefore reverted to preserve the already-declared E18 bounded profile. The remaining assurance boundary is at adjudication: an unexamined suffix must not be promoted as a fully parsed, complete trace. This is a profile/governance distinction, not a claim of unrestricted DRAT semantics.


## 10. Integration boundary — baseline at PR #1035 merge

The existing `drat_adjudication.rs` module is an abstract typed state model. Its unit tests show that a supplied `operation_count` containing operations after the terminal empty-clause index yields `Inconclusive`. The byte checker in `drat.rs` stops consuming semantic tokens at the first accepted empty clause and does not currently return a parsed suffix count or a typed adjudication input.

Therefore these two facts are **not yet an end-to-end control**: the abstract adjudicator's fail-closed rule is not automatically applied to the byte-checker result. No claim is made here that a suffix-bearing byte stream is currently detected and blocked by an integrated parser-to-adjudicator path. Closing that gap requires a separately reviewed parser/trace interface that can preserve the full parsed operation inventory without changing the established low-level checker semantics, plus an integration regression test proving the exact suffix-bearing input cannot be promoted.

Until that integration exists, the R25-12 byte checker retains its established stop-at-empty behavior; the higher-level promotion guarantee remains a specified/model-tested property, not an implemented end-to-end guarantee. Evidence persistence, retry linkage, recovery, and TECT-X authorization are also outside this PR's implemented scope.

## 9. Module 12 assurance interpretation

The parser's successful return is a low-level checker result, not by itself a TECT-X authorization or a durable event record. For this R25-12 case, the six dimensions are: detection — observed by the parser boundary; classification — typed adjudication can classify a suffix-bearing trace as `Inconclusive`; handling — no downstream promotion or dispatch is permitted while inconclusive; evidence persistence — must be bound to the exact input/proof digests and run artifacts; recovery — preserve original bytes and create a linked retry rather than overwrite; governance — keep the state `IN_PROGRESS` until exact-head checks and independent artifact review are complete. No E001–E020 input-integrity ID is assigned to a DRAT proof-suffix condition without a canonical catalog mapping; it remains `UNCLASSIFIED` for registry dispatch purposes and must fail closed.


## 11. Follow-up implementation — integrated parser-boundary adjudication

**Implementation snapshot:** `5e103a254809f76f53abe028ddbaa619d2fd64c2`  
**Branch:** `feat/r25-12-integrated-drat-adjudication`  
**Verification:** authored; exact-head CI and independent reproduction pending.

The follow-up closes the specific parser/adjudicator wiring gap without changing `verify_drat`'s established stop-at-first-empty behavior:

1. `verify_drat_adjudicated` first runs the existing authoritative low-level checker.
2. A boundary scanner locates the first empty-clause addition and counts all remaining non-comment semantic tokens. It does not parse or validate suffix records.
3. The scanner produces a typed `DratTrace` containing the profile and grammar identifiers, proof digest, parsed operation count, terminal-empty operation index, and unexamined suffix-token count.
4. A clean terminal boundary is sent to the existing typed `adjudicate` function as a fully parsed trace.
5. A suffix-bearing boundary is represented by `ParsedPrefixWithUnexaminedSuffix`; typed adjudication returns `Inconclusive`. A defense-in-depth check rejects any future unsafe promotion.
6. The additive `verify-drat-adjudicated` CLI emits the checker report, trace, and typed adjudication. Exit code 0 means complete-refutation adjudication; exit code 2 means the low-level checker accepted the bounded prefix but the assurance decision is not promotable.

Regression tests are authored for:
- a terminal empty clause with no suffix;
- semantic records after the empty clause;
- malformed tokens after the empty clause;
- whitespace and whole-line comments after the empty clause;
- preservation of the legacy low-level checker result on a suffix-bearing proof.

The low-level `verify_drat` API remains available and retains its existing bounded semantics. Callers must use `verify_drat_adjudicated` or the adjudicated CLI when they require the higher-level completion-promotion decision. The low-level report alone must not be treated as TECT-X authorization or durable evidence registration.

**Remaining limitations:** the trace scanner only inventories the unexamined suffix token count; it does not establish suffix syntax or semantics. It is not a byte-to-Lean refinement proof. Durable event persistence, retry/recovery linkage, canonical E001–E160 mapping, CampaignEvidenceRegistry registration, TECT-X authorization, C++/pinned-reference end-to-end adjudication, and independent reproduction are not implemented by this follow-up. Exact-head tests and workflow artifacts must pass before this integration is accepted.


## 12. Exact-log repair record

The PR merge-ref checks exposed two independent source issues after the initial formatting attempts:

1. Rust CNF run `52435633265` showed that rustfmt required the adjudicated CLI return expression in `main.rs` to be wrapped in a multiline `Ok(...)`. The Lean-to-Rust fixture bridge stopped at this same formatting gate.
2. Universal Eventuality Registry job `162205870893` passed compilation, unit tests, and the ResearchEventStore smoke test, then Clippy rejected the unused `index` variable in the new boundary scanner.

Commits `2847c5105d2d465a44393d8cc5f8d75ded51cf92` and `706917e9c202a862d4f2740fe74d95726b5df179` address those exact diagnostics. The latter does not change scanner semantics; it removes an unused enumeration only.

The E19 reproduction and C++17 differential/sanitizer jobs passed on the earlier inspected merge-ref run, within their E17/E18 and checker-comparison scopes. The new repair head still requires fresh exact-head formatting, tests, Clippy, Lean fixture, registry, and reproduction evidence. No result from the earlier merge ref is substituted for a post-repair result.
