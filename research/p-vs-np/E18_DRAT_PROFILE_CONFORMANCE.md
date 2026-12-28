# E18 — DRAT profile conformance corpus

**Status:** draft; corrected corpus awaiting exact-head CI and artifact inspection.

## Objective

Extend E17's pinned three-way comparison beyond a small set of examples to a deterministic conformance corpus that stresses the declared bounded text-DRAT profile. The corpus is intended to expose parser and record-boundary mismatches between the Rust checker, independent C++17 checker, and pinned DRAT-trim.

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
- truncated proof rejection against a satisfiable source.

All fixtures remain inside the declared shared bounded text profile. The corpus is deterministic and uses no random seed or generated reference binary. It builds against the same full pinned DRAT-trim commit used by E17.

## Evidence

The CI artifact drat-reference-differential-evidence contains:
- E17 upstream/synthetic corpus manifest;
- E18 profile conformance manifest;
- reference commit and reference binary SHA-256;
- C++17 checker binary SHA-256;
- exact formula/proof SHA-256 per case;
- expected verdict and all three observed verdicts.

Any disagreement or unexpected verdict fails the job. The artifact is a reproducible record of finite test outcomes, not proof of equivalence.

## Acceptance criteria

1. Exact PR-head workflow completes with all jobs successful.
2. Every E18 case receives the expected verdict from DRAT-trim, Rust, and C++17.
3. The artifact is present and its manifest includes every case and digest.
4. Rust regression tests, strict C++ warnings, and address/undefined-behavior sanitizer tests remain passing.
5. Profile divergences discovered during execution are diagnosed and either repaired or explicitly excluded with a documented reason.
6. The conflict-resolved workflow retains both E17 and E18 evidence outputs and runs the same pinned reference commit.

## R25 deletion probes

The profile-conformance runner now emits a separate `r25_deletion_probes` evidence section. It contains four non-gating probes for duplicate-source deletion multiplicity and unit-source deletion. Their observed reference/C++17/Rust outcomes and raw process output are retained, but no expected verdict is assigned yet. This prevents a mode-specific DRAT-trim behavior from being silently promoted into a general semantic rule. R25-11 remains in progress pending exact-head artifact inspection and explicit adjudication.

## Assurance boundary

This corpus does not establish full DRAT compatibility, soundness for arbitrary traces, or formal equivalence. Binary DRAT, LRAT, solver-specific extensions, and proof variables beyond the DIMACS header remain outside the bounded profile. Independent reproduction on a separately administered environment and a formal soundness/refinement argument remain separate obligations. No P versus NP claim follows from E18.

## Failure analysis — first runner termination

Initial PR-head commit: eac5cc79fff972953b84cfe49c752f45dccef7ad.

The initial strict-build job was terminated with exit code 143 before per-case output. That event did not establish a checker disagreement or identify a failing fixture. It remains classified as an inconclusive/environmental event rather than a code-level failure.

## Failure analysis — concrete conformance mismatch

On pre-reconciliation tested head 329fae6dfd193d7c32f63fae3c6e36ab89588fe2, workflow run 52356292704, strict job 161936502889, the strict C++ build, C++ self-test, Rust/C++ differential, and E17 reference differential all passed. E17 reported eight cases with zero failures. E18 executed all thirteen fixtures, but reject-truncated-proof disagreed: DRAT-trim accepted while Rust and C++17 rejected.

The fixture incorrectly used the contradictory base_cnf containing both unit clauses 1 and -1. DRAT-trim can recognize that the source formula is already UNSAT and report verification without requiring a proof trace. Consequently, this fixture did not isolate truncated-proof rejection.

The repair changes only the fixture input: use the satisfiable source p cnf 1 1 / 1 0 with proof 1 0. The proof contains a valid redundant unit addition but omits the terminal empty clause. The intended expected result is rejection by all three implementations. This is a test-fixture correction; no Rust or C++ checker implementation was changed.

The branch reconciliation commit 3c160b158fcca2ddbc8054fc31f5ebdc03559ff7 merges the current main into the PR branch and resolves the workflow conflict in .github/workflows/cpp17-drat.yml. The resolved workflow keeps the pinned E17 reference differential and adds the E18 conformance run and artifact path. The current-head CI must validate this reconciliation and corrected fixture before E18 can advance.

The corrected corpus remains pending exact-head CI and artifact inspection. Independent reproduction is a separate gate; a passing CI run is not independent reproduction.


The evidence runner parses only explicit DRAT-trim status markers (s VERIFIED / s NOT VERIFIED) as semantic verdicts. A nonzero process exit without either marker is recorded as inconclusive, not silently relabeled as a rejected proof. Each R25 probe records the reference -f mode and the Rust/C++ default modes separately; these observations are not treated as same-mode conformance evidence.

Checker stdout and stderr are captured in binary mode. Evidence stores the complete byte streams as base64 together with SHA-256 digests, while retaining bounded UTF-8 previews for human review. This avoids newline normalization or lossy decoding being mistaken for raw process evidence; R25-09 remains pending exact-head execution and tampering/round-trip review.

## Follow-up adjudication — exact status and deletion fixture semantics

The exact-head CI run on the pre-repair head exposed two fixture-contract defects. First, the truncated-proof case produces no unique DRAT-trim status line in the pinned invocation; this is INCONCLUSIVE for the reference adapter, while Rust and C++ reject the incomplete trace. The runner now declares that per-checker outcome explicitly and compares against the declared map. It does not infer rejection from a process exit code.

Second, the prior present-clause-deletion fixture used an already contradictory pair of source units. The reference could accept without consulting the deleted clause, so that fixture did not test deletion semantics. It is replaced by a four-clause, two-variable UNSAT core with no unit-propagation shortcut; the proof deletes one essential source clause and then attempts the empty clause.

E18 now invokes pinned DRAT-trim in its ordinary backward-checking mode to compare with the Rust/C++ default verifier modes. The forward -f mode remains isolated to R25 observational probes and is labeled separately. The R25 probes remain non-gating and do not freeze a normative deletion rule.


### Mode-specific correction to the truncated-proof observation

The earlier no-status-marker observation came from the forward (-f) invocation used by the pre-repair E18 runner. That observation must not be carried over to the ordinary backward-checking profile. E18 now uses default backward mode and the current 15-case corpus contract expects an explicit rejection for the truncated proof; the four R25 forward-mode probes remain separate and observational. Exact-head execution is required to confirm this corrected mode-specific expectation.
