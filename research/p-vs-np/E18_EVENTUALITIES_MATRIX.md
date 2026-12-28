# E18 eventualities matrix

Target: PR #1006, bounded text-DRAT conformance against pinned DRAT-trim.

## Branch reconciliation

- Base branch main at merge base: c80091ca87dd04c24a8aacd0c42638a5a7fba3ba.
- PR branch reconciliation commit: 3c160b158fcca2ddbc8054fc31f5ebdc03559ff7.
- The reconciliation commit merges origin/main into assurance/e18-drat-profile-conformance and resolves the only reported conflict, .github/workflows/cpp17-drat.yml.
- The resolved workflow preserves E17's pinned-reference build/differential path and adds the E18 conformance step plus both JSON evidence files to the artifact.
- GitHub's current PR metadata reports mergeable=true; compare reports behind_by=0. The branch contains the current base. This records conflict resolution only; it is not merge approval.

## Exact-head failure analysis

- Pre-reconciliation tested head: 329fae6dfd193d7c32f63fae3c6e36ab89588fe2.
- Workflow run: 52356292704; strict job: 161936502889.
- The strict C++ build, C++ self-test, Rust/C++ differential corpus, and E17 three-way reference corpus completed successfully. E17 reported 8 cases and zero failures.
- E18 completed all 13 cases but failed reject-truncated-proof: DRAT-trim accepted while Rust and C++ rejected.
- Root cause: the fixture reused base_cnf, which is already UNSAT (unit clauses 1 and -1). DRAT-trim's trivial-UNSAT handling can verify an already-UNSAT formula without requiring a terminal empty-clause proof record. The fixture therefore did not test the intended incomplete-proof property on a satisfiable source.
- Repair: use satisfiable p cnf 1 1 / 1 0 as the source and a valid but incomplete duplicate-unit addition 1 0 without the terminal empty clause. Expected verdict remains rejection. This isolates missing-terminal-empty behavior without invoking the trivial-UNSAT shortcut.
- Separate earlier runner exit 143 remains an environmental/inconclusive event and is not conflated with this later reproducible fixture mismatch.

## Eventualities

| ID | Requirement | Scenario | Expected | Evidence / observed result | Status | Remaining obligation |
|---|---|---|---|---|---|---|
| E18-01 | Conflict resolution | Merge current main into PR branch | No unresolved conflict | Reconciliation commit 3c160b158fcca2ddbc8054fc31f5ebdc03559ff7; GitHub mergeable=true; behind_by=0 | PASS | Recheck after any new push |
| E18-02 | Pinned reference identity | DRAT-trim checkout | Exact pinned commit | Prior tested head verified 2e3b2dc0ecf938addbd779d42877b6ed69d9a985 | PASS on prior head | Repeat on current head |
| E18-03 | Strict C++ build and sanitizer | Warnings + ASan/UBSan | Compile/self-test passes | Prior tested head strict build passed; sanitizer passed | PASS on prior head | Repeat on current head |
| E18-04 | Rust/C++ differential | Seven fixtures | Expected agreement | Prior tested head passed | PASS on prior head | Repeat on current head |
| E18-05 | E17 pinned reference corpus | Eight cases | Three-way expected verdicts | Prior tested head: 8 cases, 0 failures | PASS on prior head | Repeat on current head |
| E18-06 | E18 profile corpus | Thirteen fixtures | Three-way expected verdicts | Prior tested head: 12/13 matched; one bad fixture identified above | FAIL on prior head | Execute corrected fixture on current head |
| E18-07 | Per-process bounded execution | Checker stalls | Named timeout | 20-second timeout implemented | IMPLEMENTED | Exercise/retain evidence |
| E18-08 | Per-case progress | Corpus execution | Flush each case | Per-case flushed output implemented | IMPLEMENTED | Repeat on current head |
| E18-09 | Rust binary path | Release executable | Existing release binary | Workflow builds and passes rust/imia-cnf/target/release/imia-cnf | PASS on prior head | Repeat on current head |
| E18-10 | Evidence integrity | Completed corpus | 13 cases + digests + outputs | Prior failed run uploaded artifact with 13-case diagnostic manifest | PARTIAL | Inspect corrected artifact |
| E18-11 | Independent reproduction | Separate environment | Same pinned verdicts | Not performed | NOT STARTED | Independent environment |
| E18-12 | Governance | PR lifecycle | No merge before acceptance | PR remains open/draft | PASS | Keep draft until gates pass |

Current branch head at this matrix update: 0377ae8dad06011c4d5b13721445b03ac135acbf. The fixture correction commit is 5bf59638bb1bea3fb466f33ace4fddd5a1e8beb4; this matrix update is e50092d99837806584172041911dafe1bf9efbc2; the E18 narrative update is 0377ae8dad06011c4d5b13721445b03ac135acbf. Exact-head CI for 0377ae8dad06011c4d5b13721445b03ac135acbf had not yet reported a completed run when this matrix was prepared. No exact-head PASS is claimed.

Status semantics: PASS on prior head is not evidence for the current head. IN PROGRESS means current-head CI has not completed. E18 remains open until all 13 cases pass on the exact current head, the uploaded artifact is inspected, and independent reproduction/review obligations are addressed. This finite corpus does not prove DRAT equivalence or resolve P versus NP.
