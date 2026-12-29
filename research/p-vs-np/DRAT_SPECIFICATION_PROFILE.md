# DRAT Specification Profile for IMIA

**Status:** draft; reference-backed conformance tests required before broad compatibility is claimed.

## Scope and reference grammar

The DRAT-trim documentation describes an ordered sequence of comments, clause additions, and deletions. Clauses are whitespace-delimited literal sequences terminated by zero; proof order matters. A refutation must contain the empty clause, and records after it are redundant and ignored by DRAT-trim.

Reference: https://github.com/marijnheule/drat-trim

## Required profile decisions

| Topic | Contract to freeze | Current PR observation |
|---|---|---|
| Clause framing | Token-stream grammar, not physical-line framing | Rust and C++ aggregate whitespace-delimited tokens across physical lines; pinned-reference behavior must be tested with nontrivial proof fixtures |
| Comments / whitespace | Documented comment grammar; tab is listed as blank whitespace | Whole-line comments and spaces are covered by nontrivial fixtures; pinned source preflight excludes HT from its ASCII text whitelist, so HT remains an explicit unresolved reference/profile divergence |
| Deletions | Ordered operation on active clause database; ignore unit-clause deletions; remove one occurrence of a present non-unit clause; absent deletion is a no-op | Rust and C++ implement unit-deletion ignore and single-occurrence deletion; hosted differential checks pending |
| Absent deletion | Match pinned reference behavior | Current code treats as no-op; retain only with fixture |
| Duplicate literals | Reject/normalize/preserve per selected profile | Current code rejects |
| Tautological clauses | Define source and proof treatment | Current code rejects |
| Empty clause | Valid derived terminal clause | Current code requires final empty addition |
| Post-empty records | Ignore semantic effects after the first empty clause. The strict IMIA profile still requires complete, well-formed suffix records and rejects malformed, out-of-range, duplicate, tautological, or truncated suffixes | Rust and C++ syntax-validate suffix records without further RUP/RAT evaluation or database mutation. Pinned DRAT-trim is more permissive after the terminal empty clause: it accepted a valid suffix and the tested unterminated numeric suffix, while rejecting a nonnumeric malformed token. This is an explicit reference divergence, not three-way syntax conformance. The adjudicated Rust API keeps suffix-bearing traces inconclusive |
| Binary/compressed variants | Explicitly unsupported unless separately implemented | Current parser is UTF-8 text-only |
| Literal range | Bound by DIMACS variables and safe integer conversion | Range check exists |

## Critical input distinction

The pinned DRAT-trim README at commit `2e3b2dc0ecf938addbd779d42877b6ed69d9a985` states that DIMACS formulas are multisets, a deletion removes one occurrence, absent deletions are ignored, and unit-clause deletions are ignored by design. See the [pinned README](https://github.com/marijnheule/drat-trim/blob/2e3b2dc0ecf938addbd779d42877b6ed69d9a985/README.md). These are reference-implementation semantics for this bounded profile, not a claim that DRAT-trim is an infallible normative oracle.

The Rust and C++ checkers preserve unit clauses when a unit deletion is encountered, and their vector-backed clause databases remove only one matching non-unit occurrence. The first hosted E18 artifact passed its manifest validator, but post-run inspection found that all 12 expected-positive fixtures used source formulas already UNSAT by the pinned checker's initial-formula path (including unit-propagation UNSAT for the duplicate-clause case). Those outputs do not establish the intended positive proof-operation semantics. A follow-up corpus now uses nontrivial UNSAT cores and deletion-sensitive RUP/RAT witnesses; its exact-head run and independent artifact review remain pending. Repeated duplicate deletion remains covered by Rust and C++ checker-specific regressions; a three-way fixture must demonstrate a state-sensitive distinction without relying on an already-UNSAT shortcut.

## Conformance corpus

Include clauses split across lines; multiple clauses on one line; comments/blank lines; CRLF/LF; truncation at each byte boundary; duplicate source clauses and repeated deletions; absent/unit deletions; tautologies; empty source/derived clauses; trailing records after empty; integer extremes; valid RUP, valid RAT, invalid RAT, and mixed sequences.

For each fixture preserve exact bytes, expected verdict from a pinned reference checker, tool version/binary digest, and IMIA result.

## Release rule

Until the parser accepts the declared grammar and differential tests agree with a pinned reference, describe the checker as a restricted text-DRAT prototype, not a general DRAT-compatible verifier.


## R25 deletion adjudication (pending)

The PR adds four non-gating probes: delete one of two identical source clauses; delete both; delete a third absent occurrence; and delete a source unit clause using pinned DRAT-trim forward-UNSAT (-f) mode. Each probe preserves exact formula/proof digests, raw stdout/stderr, exit codes, and all checker verdicts. They have no expected verdict until the pinned-reference observations are reviewed.

These probes are mode-specific observations, not same-mode conformance evidence: DRAT-trim runs with -f while Rust/C++ use their default verifier modes. They do not supersede or broaden the bounded deletion behavior already stated in the profile table. The Rust regression separately checks that each deletion removes one duplicate occurrence and that a later absent deletion is counted as ignored. This is an implementation regression, not independent proof of reference equivalence.


## R25 hosted-artifact audit — probe shortcut corrected

The first hosted artifact passed all 15 E18 cases, but its four separate R25 observational probes were not valid deletion evidence: their source formulas contained complementary unit clauses, and DRAT-trim reported the initial-formula shortcut before evaluating the intended deletion trace. The raw output was retained; the R25 probes are not adjudicated from that run.

The current duplicate-deletion probes use a five-clause two-variable UNSAT formula with two copies of (1 or 2) and the other three clauses (1 or not-2), (not-1 or 2), (not-1 or not-2). After one, two, or three deletion records, the proof attempts 1, -1, and the empty clause. One deletion preserves the remaining duplicate and the UNSAT core; two deletions remove both copies and make the source satisfiable; a third deletion is absent. The unit-deletion probe uses source unit 1 plus four conditional clauses over variables 2 and 3; deleting unit 1 before re-adding it distinguishes ignored-unit deletion from applied deletion. Python structural regression tests and Rust semantic regressions guard these cases against the earlier trivial-UNSAT shortcut. Exact-head hosted artifact review remains required.


## R25 evidence validation boundary

The hosted evidence validator now validates the observational R25 probe collection independently of E18 verdict adjudication. It checks exact probe identity/order, binds CNF and proof hashes to the committed fixture generator, enforces the recorded checker modes and pending-review status, verifies raw stdout/stderr base64 round-trips and SHA-256 digests, checks decoded previews, and recomputes reported outcomes from raw reference status lines and Rust/C++ exit codes. It deliberately does not add expected verdicts or promote an observational probe to conformance. A valid artifact manifest alone is insufficient; both the evidence structure and exact bytes must validate.


## R25 hosted probe observations (head 382ed740)

The E19 run at `382ed740805018250e84a62dc7c5c9a6d6f0be88` completed successfully. Its retained artifact manifest verified, and the R25 raw stdout/stderr base64 streams independently reproduced their recorded SHA-256 digests. The observed outcomes were: one duplicate deletion accepted by all three invocations; deleting both copies rejected by all three; a third absent deletion followed by the same invalid addition rejected by all three; and source-unit deletion accepted by all three, with Rust/C++ reporting one ignored unit deletion. DRAT-trim logs show forward proof verification and core processing rather than an initial-formula shortcut.

These observations are not a normative profile decision or a same-mode conformance claim: DRAT-trim used `-f`, Rust/C++ used defaults, and the new R25-aware evidence validator has not yet run on this artifact's exact source head. R25-11 remains IN PROGRESS.


## Explicit deletion accounting

For the selected compatibility profile, the checker preserves three distinct outcomes: a present non-unit clause deletion removes exactly one matching multiset occurrence; a present unit-clause deletion is ignored and increments `ignored_unit_deletions`; an absent clause deletion is ignored and increments `ignored_deletions`. The distinction is observable accounting and must not change the active clause database. Regression fixtures must include an absent unit clause as well as a present unit clause so the two branches cannot collapse into one counter.


## Exact-head failure ledger — PR #1066

The initial merge-head CI run exposed a stale unit-deletion assertion: a present unit deletion was still expected in the absent-deletion counter. The normative accounting is now three-way: present unit → `ignored_unit_deletions`; absent clause → `ignored_deletions`; present non-unit → remove exactly one occurrence and increment `deletions`. The dedicated DRAT workflow also scoped formatting to the `imia-cnf` package because its previous workspace-wide command failed on formatting drift in the separate `assurance` package. These are repair hypotheses grounded in the exact-head logs; both require a new hosted run before being marked PASS.


## Post-terminal suffix policy correction — follow-up to PR #1081

The exact-head corpus exposed two distinct gaps. Rust rejected a well-formed suffix that C++ and DRAT-trim accepted; C++ accepted malformed suffix tokens that Rust and DRAT-trim rejected. The strict IMIA profile therefore requires complete, well-formed suffix records while ignoring their semantic effects. Subsequent exact-head testing also showed that pinned DRAT-trim accepts an unterminated numeric suffix after the terminal empty clause. The pinned implementation is consequently a useful semantic reference but not an oracle for this stricter suffix-syntax rule.

The follow-up changes Rust and C++ to syntax-validate suffix records without applying database mutations or RUP/RAT checks. The corpus expects all three implementations to accept a valid in-range suffix and to reject a malformed nonnumeric suffix. For an unterminated numeric suffix, Rust and C++ reject while pinned DRAT-trim accepts; this expected divergence is retained explicitly. The separate Rust adjudication API remains conservative and records suffix-bearing traces as inconclusive rather than silently promoting them.

This correction does not change DIMACS literal-range bounds or the original absent-deletion fixture diagnosis. It is a newly discovered parser-profile conformance gap.
