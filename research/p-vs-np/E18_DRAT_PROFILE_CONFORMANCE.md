# E18 — DRAT profile conformance corpus

**Status:** revised nontrivial fixture corpus in follow-up PR; exact-head CI and artifact inspection pending.

## Objective

Extend E17's pinned three-way comparison beyond a small set of examples to a deterministic conformance corpus that stresses the declared bounded text-DRAT profile. The corpus is intended to expose parser and record-boundary mismatches between the Rust checker, independent C++17 checker, and pinned DRAT-trim.

## Cases

The corpus records exact CNF/proof SHA-256 digests and verdicts for:
- leading/trailing spaces, LF and CRLF; horizontal-tab handling is excluded from the shared profile pending reference/parser adjudication;
- blank lines and comment lines;
- a clause split across physical lines;
- multiple proof records on one physical line;
- valid proof records after the first empty clause;
- malformed trailing bytes after the first empty clause;
- deletion of a present clause, an absent clause, and a unit clause;
- one-of-two duplicate-clause deletion, where the remaining occurrence is required by a later RUP addition;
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

The truncated-proof and malformed-tail cases record checker-specific expectations: Rust and C++ reject the incomplete trace but accept syntactically malformed bytes only when those bytes occur after the first derived empty clause; DRAT-trim is INCONCLUSIVE whenever it emits no unique complete `s VERIFIED` or `s NOT VERIFIED` status line. A nonzero process exit is retained as process evidence but is not itself promoted to a semantic verdict. Exact stdout/stderr bytes are retained as base64 with SHA-256 digests and bounded decoded previews. The reference is invoked in its default backward-checking mode, which honors ordered non-unit deletion operations; `-f` forward mode is not used as the deletion-conformance oracle.

## Acceptance criteria

1. Exact PR-head workflow completes with all jobs successful.
2. Every E18 case receives the expected verdict from DRAT-trim, Rust, and C++17.
3. The artifact is present and its manifest includes every case and digest.
4. Rust regression tests, strict C++ warnings, and address/undefined-behavior sanitizer tests remain passing.
5. Profile divergences discovered during execution are diagnosed and either repaired or explicitly excluded with a documented reason.
6. The conflict-resolved workflow retains both E17 and E18 evidence outputs and runs the same pinned reference commit.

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


## Failure analysis — reference shortcut invalidated positive-case evidence

After E19 completed at PR #1025 head `c84410d20a7aee96e50864f3527e238caf6a9173`, the downloaded `drat-profile-conformance.json` was inspected. All eight artifact checksum entries verified, and the E19 manifest validator reported PASS. However, the 12 expected-positive E18 cases used source formulas that were already UNSAT before proof checking: eight used the contradictory-unit formula, the present/absent deletion cases used contradictory units, the unit-deletion case used contradictory units, and the duplicate-nonunit case was reported by DRAT-trim as UNSAT via unit propagation on the input instance.

The pinned reference output for these cases therefore included its initial-formula UNSAT/ unit-propagation shortcut. A resulting `s VERIFIED` did not establish that the reference parsed or evaluated the intended proof operations. In particular, the artifact's 15-case count and zero disagreement count must not be represented as 12 positive semantic-conformance confirmations. The three satisfiable-source negative cases did enter forward proof verification and remain useful for their narrower rejection checks.

The follow-up corpus replaces trivial-UNSAT positive inputs with a four-clause, non-unit-propagation UNSAT core and constructs deletion fixtures where the tested operation changes whether a subsequent RUP/RAT addition is valid. The duplicate-clause fixture is designed so that one deletion leaves one logically necessary occurrence: removing all duplicates at once makes the next addition invalid. The unit-deletion fixture similarly makes a later addition depend on the retained unit. These fixtures still require exact-head CI and independent artifact review before any reference-conformance claim is restored.

This finding does not invalidate the E19 artifact's byte hashes, manifest check, or successful execution status. It narrows the semantic conclusions that can be drawn from the earlier E18 positive fixtures.


## Source-backed whitespace boundary

The pinned `drat-trim.c` source at `2e3b2dc0ecf938addbd779d42877b6ed69d9a985` contains a proof-file preflight `binChar` predicate whose documented ASCII whitelist includes LF, CR, space, hyphen, digits, `c`, and `d`, but not horizontal tab (HT, 0x09). Its preflight can therefore switch to binary-mode checking when a tab appears in an otherwise text-DRAT proof. The upstream README grammar defines tab as blank whitespace. This is a source/documentation mismatch, not yet a tested semantic verdict. The corrected shared-profile whitespace fixture uses spaces and CRLF only; HT remains an explicit unresolved profile divergence and must not be silently treated as a passing text-DRAT case.


## Follow-up fixture audit — deletion witnesses and verdict evidence

A review of the replacement corpus found that the unit-deletion probe targeted `d 3 0`, although the source unit clause is `1`; it therefore did not exercise unit deletion. The present-clause and duplicate-clause traces also used unrelated `4` / `-4` additions rather than a refutation derived from their independent non-unit-propagation UNSAT core.

The corrected probes delete `1` for the unit case and then require a redundant `1` addition; acceptance therefore depends on the reference's documented rule that unit deletion is ignored. Present and duplicate non-unit deletion now use a later `2 3` addition whose RUP validity depends on whether one copy of `1 2` remains, followed by the valid `5`, `-5`, empty-clause refutation of the separate four-clause core. The single-copy case must reject; the duplicate case must accept.

The truncated-proof case is checker-specific: Rust and C++ must reject, while the pinned reference is expected to be inconclusive if it emits no unique status marker. The runner no longer treats a nonzero exit code alone as a semantic rejection. Exact process bytes are retained and hashed. Exact-head CI and independent artifact review remain pending.
