# E18 eventualities matrix

Target: PR #1006, bounded text-DRAT conformance against pinned DRAT-trim.

## Branch reconciliation and merge

- Base branch main at merge base: c80091ca87dd04c24a8aacd0c42638a5a7fba3ba.
- PR branch reconciliation commit: 3c160b158fcca2ddbc8054fc31f5ebdc03559ff7.
- The reconciliation commit merges origin/main into assurance/e18-drat-profile-conformance and resolves the conflict in .github/workflows/cpp17-drat.yml.
- The resolved workflow preserves E17's pinned-reference differential path and adds the E18 conformance step plus both JSON evidence files to the artifact.
- PR #1006 was subsequently merged by GitHub at merge commit 028b2fdbd0a30fa9fbac19d3fd08ac32e816b100. This status is recorded from GitHub PR metadata; the merge action was not performed as part of this verification pass.

## Failure analysis and repair

- Earlier tested head 329fae6dfd193d7c32f63fae3c6e36ab89588fe2 had 12/13 E18 cases matching. The mismatch was reject-truncated-proof.
- Root cause: the fixture reused base_cnf, which was already UNSAT (unit clauses 1 and -1). DRAT-trim's trivial-UNSAT handling could verify the already-UNSAT formula without requiring a terminal empty-clause proof record. The fixture did not isolate incomplete-proof behavior on a satisfiable source.
- Repair commit: 5bf59638bb1bea3fb466f33ace4fddd5a1e8beb4. The corrected fixture uses satisfiable p cnf 1 1 / 1 0 and a valid but incomplete duplicate-unit addition 1 0 without a terminal empty clause. All three checkers reject it as expected.
- The separate earlier runner exit 143 remains an environmental/inconclusive event and is not conflated with the fixture mismatch.

## Exact-head verification

- Tested PR head: 2e7440b4be01646f9bd9365ae6ccb1fd0dcf7e21.
- C++17 workflow run: 52357364397.
- Strict build/differential job: 161940201766 — SUCCESS. Strict C++17 build, C++ unit/adversarial fixtures, Rust/C++ differential, pinned DRAT-trim build, E17 reference differential, E18 profile conformance, evidence upload, and Rust regression suite all completed successfully.
- Sanitizer job: 161940201033 — SUCCESS. Address/undefined-behavior sanitizer build and fixtures completed.
- Other exact-head checks observed successful: M51 equivalence (52357364393), independent SageMath Jordan-quiver reference (52357364380), C++ CNF witness verifier (52357364447), Lean identity obligation (52357364387), M51 ResearchOS assurance (52357364469), E14 Lean kernel axiom fixture (52357364414), polynomial representation equivalence (52357364481), real Lean replay integration (52357364509), E14 Lean dependency exporter smoke (52357364300), and canonical polynomial coefficients (52357364420).
- E17 evidence: 8 cases, zero failures; Rust, C++17, and pinned DRAT-trim agreed with expected verdicts on every case.
- E18 evidence: 13 cases, zero failures; all three checkers agreed with expected verdicts on every case, including corrected reject-truncated-proof.
- Pinned reference identity: drat-trim commit and verified checkout HEAD both 2e3b2dc0ecf938addbd779d42877b6ed69d9a985; reference binary SHA-256 0d87ba41f2bbb8ab6901a7d8067e18d3e4cbd6dcaf49f4d3e52aa35464ca33f2.
- Artifact: drat-reference-differential-evidence, artifact ID 18077295094; GitHub artifact digest sha256:a85e22b4c3422766fce2ca73e9be82c2494dc7138b4acdac827d9fa71875ba0c.
- Downloaded evidence JSON SHA-256: drat-reference-evidence.json 0957c2be77b6b8a59411b0e4a28f283a773c5b244b8a07a526765840d3861d2f; drat-profile-conformance.json 710109a3472b6f9ad416a824ab3cceebc8b1e0a061d9ec78bb2da030a20be2d0.
- Independent reproduction in a separate environment was not performed in this pass. CI's Rust/C++/pinned-reference comparison is differential evidence, not independent reproduction.

## Eventualities

| ID | Requirement | Evidence / observed result | Status |
|---|---|---|---|
| E18-01 | Resolve workflow conflict | Reconciliation commit 3c160b158fcca2ddbc8054fc31f5ebdc03559ff7; PR merged | PASS |
| E18-02 | Verify pinned reference identity | Exact commit and checkout HEAD verified; binary digest recorded | PASS |
| E18-03 | Strict C++ build and sanitizers | Strict job and sanitizer job successful on exact PR head | PASS |
| E18-04 | Rust/C++ differential | Strict job completed successfully | PASS |
| E18-05 | E17 pinned-reference corpus | 8 cases, zero failures | PASS |
| E18-06 | E18 profile corpus | 13 cases, zero failures | PASS |
| E18-07 | Bounded execution | 20-second per-process timeout implemented and run in exact-head corpus | PASS |
| E18-08 | Per-case progress and evidence | Per-case outputs/verdicts/digests present in artifact | PASS |
| E18-09 | Rust release binary path | Correct release executable built and exercised | PASS |
| E18-10 | Evidence integrity | Artifact downloaded and both JSON files inspected; digests recorded | PASS |
| E18-11 | Independent reproduction | Separate environment not used | OUTSTANDING |
| E18-12 | Governance | PR #1006 merged at 028b2fdbd0a30fa9fbac19d3fd08ac32e816b100 | MERGED; independent reproduction remains outstanding |

## Assurance boundary

This establishes finite-corpus conformance and successful exact-head CI for the bounded text-DRAT profile. It does not establish full DRAT-trim compatibility, unrestricted DRAT soundness, formal equivalence, or any result about P versus NP. Independent reproduction remains a distinct outstanding assurance obligation.
