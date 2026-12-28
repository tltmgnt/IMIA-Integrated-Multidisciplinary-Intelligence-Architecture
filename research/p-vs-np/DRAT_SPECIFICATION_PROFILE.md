# DRAT Specification Profile for IMIA

**Status:** draft; reference-backed conformance tests required before broad compatibility is claimed.

## Scope and reference grammar

The DRAT-trim documentation describes an ordered sequence of comments, clause additions, and deletions. Clauses are whitespace-delimited literal sequences terminated by zero; proof order matters. A refutation must contain the empty clause, and records after it are redundant and ignored by DRAT-trim.

Reference: https://github.com/marijnheule/drat-trim

## Required profile decisions

| Topic | Contract to freeze | Current PR observation |
|---|---|---|
| Clause framing | Token-stream grammar, not physical-line framing | Rust and C++ parse whitespace-delimited token streams; exact profile conformance remains bounded by the retained corpus |
| Comments | Documented comment grammar | First-token c recognized; byte-level coverage needed |
| Deletions | Ordered operation on an active clause multiset; one matching occurrence is removed | Rust/C++ remove one matching occurrence; pinned reference behavior is captured by R25 probes; unit deletion remains mode-sensitive and pending |
| Absent deletion | Match pinned reference behavior | Current code treats as no-op; retain only with fixture |
| Duplicate literals | Reject/normalize/preserve per selected profile | Current code rejects |
| Tautological clauses | Define source and proof treatment | Current code rejects |
| Empty clause | Valid derived terminal clause | Current code requires final empty addition |
| Post-empty records | Ignore records after the first empty clause, as DRAT-trim specifies | C++ and Rust implementations accept syntactically valid trailing records; reference differential test required |
| Binary/compressed variants | Explicitly unsupported unless separately implemented | Current parser is UTF-8 text-only |
| Literal range | Bound by DIMACS variables and safe integer conversion | Range check exists |

## Critical input distinction

The DRAT-trim documentation distinguishes the input formula as a multiset of clauses from the ordered sequence of proof operations. Clause identity and active-database multiplicity must not be conflated. Deletion must remove the correct occurrence under the chosen profile.

## R25 deletion adjudication (pending)

The E18 profile corpus is supplemented by four R25 probes: delete one of two identical source clauses; delete both; delete a third absent occurrence; and delete a source unit clause in pinned DRAT-trim forward-UNSAT (`-f`) mode. The probes retain exact formula/proof digests, raw stdout/stderr, exit codes, and all three checker verdicts. They deliberately have no expected verdict until the pinned-reference observations are reviewed. In particular, a reference mode's handling of unit deletion must not be generalized to every DRAT mode or silently treated as the abstract profile rule.

The Rust regression test asserts the implementation's multiset behavior: each deletion removes one occurrence, and a subsequent absent deletion is counted as ignored. This is an implementation regression, not independent proof that the reference profile is identical.

## Conformance corpus

Include clauses split across lines; multiple clauses on one line; comments/blank lines; CRLF/LF; truncation at each byte boundary; duplicate source clauses and repeated deletions; absent/unit deletions; tautologies; empty source/derived clauses; trailing records after empty; integer extremes; valid RUP, valid RAT, invalid RAT, and mixed sequences.

For each fixture preserve exact bytes, expected verdict from a pinned reference checker, tool version/binary digest, and IMIA result.

## Release rule

Until the parser accepts the declared grammar and differential tests agree with a pinned reference, describe the checker as a restricted text-DRAT prototype, not a general DRAT-compatible verifier.
