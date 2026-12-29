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

The truncated-proof case expects explicit rejection from all three checkers (`s NOT VERIFIED` from DRAT-trim); a nonzero process exit alone is not promoted to a semantic verdict. Terminal-suffix cases separate semantic handling from syntax validation: Rust and C++ ignore suffix semantics but require complete, well-formed records. Pinned DRAT-trim accepts valid suffix records and, in the added unterminated-numeric-suffix probe, also accepts the incomplete suffix after the terminal empty clause; it rejects the tested nonnumeric malformed token. The corpus records this as an expected reference divergence rather than claiming three-way suffix-syntax conformance. The runner accepts only one exact `s VERIFIED` or `s NOT VERIFIED` status line; missing or ambiguous markers remain inconclusive. Exact stdout/stderr bytes are retained as base64 with SHA-256 digests and bounded decoded previews. The reference is invoked in its default backward-checking mode.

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

The follow-up corpus replaces trivial-UNSAT positive inputs with a four-clause, non-unit-propagation UNSAT core. The earlier present-clause deletion witness was not core-dependent: DRAT-trim's backward core extraction could omit its unrelated invalid intermediate addition, so its acceptance did not establish deletion semantics. The replacement deletes one essential clause from the four-clause core and then attempts the terminal empty clause; this forces the deletion to affect the proof's final core. The duplicate-clause fixture retains a separate one-copy-remains witness, and the unit-deletion fixture targets the actual source unit. Exact-head CI and independent artifact review remain required.

This finding does not invalidate the E19 artifact's byte hashes, manifest check, or successful execution status. It narrows the semantic conclusions that can be drawn from the earlier E18 positive fixtures.


## Source-backed whitespace boundary

The pinned `drat-trim.c` source at `2e3b2dc0ecf938addbd779d42877b6ed69d9a985` contains a proof-file preflight `binChar` predicate whose documented ASCII whitelist includes LF, CR, space, hyphen, digits, `c`, and `d`, but not horizontal tab (HT, 0x09). Its preflight can therefore switch to binary-mode checking when a tab appears in an otherwise text-DRAT proof. The upstream README grammar defines tab as blank whitespace. This is a source/documentation mismatch, not yet a tested semantic verdict. The corrected shared-profile whitespace fixture uses spaces and CRLF only; HT remains an explicit unresolved profile divergence and must not be silently treated as a passing text-DRAT case.


## Follow-up fixture audit — deletion witnesses and verdict evidence

The current R25 duplicate-deletion fixture is a five-clause, two-variable UNSAT formula containing two copies of (1 or 2) plus (1 or not-2), (not-1 or 2), and (not-1 or not-2). Each probe deletes the duplicated clause one, two, or three times, then attempts the RUP sequence 1, -1, and the empty clause. One deletion leaves the four-clause UNSAT core intact and the additions are valid; two deletions remove both copies, make the source satisfiable, and invalidate the first addition; the third deletion is absent and must not change that outcome.

The current unit-deletion fixture is p cnf 3 5 with source unit 1 and the four conditional clauses (not-1 or 2 or 3), (not-1 or 2 or not-3), (not-1 or not-2 or 3), and (not-1 or not-2 or not-3). Its proof deletes 1, then adds 1, 2, -2, and the empty clause. The source unit activates a non-unit-propagation contradiction; if deletion is ignored, re-adding 1 is RUP and the refutation completes, whereas applying the deletion makes the source satisfiable and invalidates that addition. These remain mode-labeled observations (DRAT-trim -f versus Rust/C++ defaults), not same-mode conformance assertions.

The truncated-proof case now expects the pinned reference's explicit `s NOT VERIFIED` verdict as well as Rust/C++ rejection; the earlier INCONCLUSIVE expectation was contradicted by the captured exact status marker. The malformed-tail fixture now contains an actual newline-terminated malformed token, not a literal backslash-plus-n sequence. In E18's default backward-checking mode, pinned DRAT-trim, Rust, and C++ all reject that nonnumeric suffix; the E17 forward-checking invocation is a separate mode and is not used to infer this E18 verdict. Exact process bytes are retained and hashed. Exact-head CI and independent artifact review remain pending.


## R25 deletion probes

The profile-conformance runner emits a separate r25_deletion_probes evidence section containing four non-gating observations for duplicate-source deletion multiplicity and source-unit deletion. Each record retains formula/proof digests, checker modes, exact process output bytes, exit codes, and observed verdicts. No expected verdict is assigned before explicit reference-mode adjudication.

The probes compare pinned DRAT-trim forward-UNSAT (-f) against Rust/C++ default modes and therefore are observational only, not same-mode conformance assertions. R25-11 remains IN PROGRESS pending exact-head artifact inspection and adjudication.


## R25 probe audit — nontrivial deletion-sensitive inputs

The first retained E19 artifact showed all four R25 probes accepted. Inspection found that their source formulas contained contradictory unit clauses, so DRAT-trim could short-circuit as trivially UNSAT without exercising the deletion sequence. Those observations are retained as a failed fixture design, not as evidence about deletion semantics.

The probes have been replaced with a five-clause two-variable core containing two copies of one essential clause. One deletion leaves the core UNSAT; deleting both copies makes it SAT. The unit-deletion probe now uses one source unit that activates a four-clause conditional UNSAT core with no unit-propagation shortcut; its proof tests whether deleting that source unit changes the validity of the subsequent unit addition. Regression tests guard against reintroducing trivial contradictory-unit fixtures. The corrected probe run and artifact review are pending.


## R25 evidence-validator coverage

The independent reproduction validator now checks the four R25 observational records in addition to the E17/E18/E23/E24 corpora. It binds formula/proof hashes to the committed probe fixtures, validates checker-mode metadata and pending-review state, verifies retained raw stdout/stderr bytes and digests, and recomputes observed results from those bytes. It intentionally does not impose expected R25 verdicts or convert the probes into normative same-mode conformance claims. Exact-head execution and artifact review remain pending.


## Follow-up finding — post-terminal syntax validation

PR #1081's exact-head E19 run passed its declared corpus, but review of per-checker outcomes exposed a policy defect: Rust rejected a well-formed post-empty record while C++ accepted malformed trailing tokens. The follow-up changes Rust and C++ to validate complete suffix syntax without applying further semantic operations. The new exact-head corpus confirms a valid in-range suffix is accepted by all three implementations and a nonnumeric malformed suffix is rejected by all three. It also records a stricter-profile divergence: Rust and C++ reject an unterminated numeric suffix, while pinned DRAT-trim accepts it after the terminal empty clause. The Rust adjudicated API continues to report suffix-bearing traces as inconclusive.

This is a new implementation/profile correction discovered by differential review; it is distinct from the original defective newline fixture. Exact-head follow-up CI and independent reproduction remain pending.


## E22 oracle audit — stale expected outcomes identified

On exact follow-up commit \`4ae3d11068a93c3f70abd4c81e4ec1d077464881\`, E19 run \`52576688704\` independently rebuilt Rust, C++17, and pinned DRAT-trim. The 16-case E18 profile corpus passed with zero failures. The 192-case E22 fuzz stage reported 23 failures, all in \`valid-trailing-record-*\` cases.

The artifact's expected map still said Rust should reject a syntactically valid post-terminal record, while all three observed checkers accepted it. This was a stale fuzz oracle inherited from the pre-correction behavior, not 23 independent implementation defects. The evidence was retained:
- E19 artifact ID: \`18166514356\`
- ZIP SHA-256: \`7704b03cf176f7fa001f9fb9bb4c20f4d7b85df74796b326d323085a20e8e9f6\`
- E22 JSON SHA-256: \`bfb8feb062a3dd2332c84e1f1e9faea5ef8fa92f394fad378fb60da5ed801593\`
- E18 profile JSON SHA-256: \`c25b417cacc3072df6f3282a853c4a6b7f725356f513eef76b5893143dbc2645\`

The fuzz generator and regression expectations were corrected so the valid-trailing-record family expects acceptance from Rust, C++17, and DRAT-trim. The 4ba2e9f run was superseded by later continuity/matrix updates and a merge of latest main. Current PR head at this entry is \`9804585432d31e349ffd34d8ed77b69198ac390b\`; latest E19 run \`52577982155\` and C++17 run \`52577982067\` are queued, with DRAT assurance \`52577982180\` queued/pending. These are not completed results. The older E22 failure remains a preserved historical result and is not relabeled as a pass.
