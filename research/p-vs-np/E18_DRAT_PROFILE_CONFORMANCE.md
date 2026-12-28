# E18 — DRAT profile conformance corpus

**Status:** draft; exact-head CI, reference verdicts, and review pending.

## Objective

Extend E17's pinned three-way comparison beyond a small set of examples to a deterministic conformance corpus that stresses the declared bounded text-DRAT profile. This is intended to expose parser and record-boundary mismatches between the Rust checker, independent C++17 checker, and pinned DRAT-trim.

## Cases

The corpus records exact CNF/proof SHA-256 digests and verdicts for:
- leading/trailing whitespace, tabs, LF and CRLF;
- blank lines and comment lines;
- a clause split across physical lines;
- multiple proof records on one physical line;
- valid proof records after the first empty clause;
- malformed trailing bytes after the first empty clause;
- deletion of a present clause and deletion of an absent clause;
- satisfiable-source empty-clause rejection;
- nonredundant addition rejection;
- truncated proof rejection.

All fixtures remain inside the declared shared bounded text profile. The corpus is deterministic and uses no random seed or generated reference binary. It builds against the same full pinned DRAT-trim commit used by E17.

## Evidence

The CI artifact `drat-reference-differential-evidence` contains:
- E17 upstream/synthetic corpus manifest;
- E18 profile conformance manifest;
- reference commit and reference binary SHA-256;
- C++17 checker binary SHA-256;
- exact formula/proof SHA-256 per case;
- expected verdict and all three observed verdicts.

Any disagreement or unexpected verdict fails the job. An artifact is not created as proof of equivalence; it is a reproducible record of finite test outcomes.

## Acceptance criteria

1. Exact PR-head workflow completes with all jobs successful.
2. Every E18 case receives the expected verdict from DRAT-trim, Rust, and C++17.
3. The artifact is present and its manifest includes every case and digest.
4. Rust regression tests, strict C++ warnings, and address/undefined-behavior sanitizer tests remain passing.
5. Profile divergences discovered during execution are diagnosed and either repaired or explicitly excluded with a documented reason.

## Assurance boundary

This corpus does not establish full DRAT compatibility, soundness for arbitrary traces, or formal equivalence. Binary DRAT, LRAT, solver-specific extensions, and proof variables beyond the DIMACS header remain outside the bounded profile. Independent reproduction on a separately administered environment and a formal soundness/refinement argument remain separate obligations. No P versus NP claim follows from E18.

## Failure analysis — initial exact-head run

Initial PR-head commit: `eac5cc79fff972953b84cfe49c752f45dccef7ad`.

The `strict-build-and-differential` job completed the strict C++ build, C++ self-test, Rust/C++ differential corpus, and E17 pinned DRAT-trim comparison. It then entered the E18 conformance script and the runner terminated the process with exit code 143 and an explicit runner-shutdown signal. No individual case verdict or assertion failure was emitted, so the evidence does **not** establish a checker disagreement or a specific failing fixture.

Repair hypothesis: repeated `cargo run` invocations and unbounded checker subprocesses made the test harness unnecessarily expensive and provided no per-case progress before process termination. The repair compiles Rust once (the workflow already performs `cargo build`), invokes `target/debug/imia-cnf` directly, adds a 20-second per-checker subprocess timeout, and flushes each case result immediately. This is a bounded-harness improvement; it does not presume that the runner shutdown was caused by a checker defect.

The next exact-head run must determine whether the prior termination was environmental or exposed a particular fixture/compatibility issue. The E18 acceptance gate remains open until all cases complete and the artifact is inspected.
