# DRAT Specification Profile for IMIA

**Status:** draft; reference-backed conformance tests required before broad compatibility is claimed.

## Scope and reference grammar

The DRAT-trim documentation describes an ordered sequence of comments, clause additions, and deletions. Clauses are whitespace-delimited literal sequences terminated by zero; proof order matters. A refutation must contain the empty clause, and records after it are redundant and ignored by DRAT-trim.

Reference: https://github.com/marijnheule/drat-trim

## Required profile decisions

| Topic | Contract to freeze | Current PR observation |
|---|---|---|
| Clause framing | Token-stream grammar, not physical-line framing | Current code parses each physical line as a clause; open compatibility gap |
| Comments | Documented comment grammar | First-token c recognized; byte-level coverage needed |
| Deletions | Ordered operation on active clause database; ignore unit-clause deletions; remove one occurrence of a present non-unit clause; absent deletion is a no-op | Rust and C++ implement unit-deletion ignore and single-occurrence deletion; hosted differential checks pending |
| Absent deletion | Match pinned reference behavior | Current code treats as no-op; retain only with fixture |
| Duplicate literals | Reject/normalize/preserve per selected profile | Current code rejects |
| Tautological clauses | Define source and proof treatment | Current code rejects |
| Empty clause | Valid derived terminal clause | Current code requires final empty addition |
| Post-empty records | Ignore records after the first empty clause, as DRAT-trim specifies | C++ and Rust implementations accept syntactically valid trailing records; reference differential test required |
| Binary/compressed variants | Explicitly unsupported unless separately implemented | Current parser is UTF-8 text-only |
| Literal range | Bound by DIMACS variables and safe integer conversion | Range check exists |

## Critical input distinction

The pinned DRAT-trim README at commit `2e3b2dc0ecf938addbd779d42877b6ed69d9a985` states that DIMACS formulas are multisets, a deletion removes one occurrence, absent deletions are ignored, and unit-clause deletions are ignored by design. See the [pinned README](https://github.com/marijnheule/drat-trim/blob/2e3b2dc0ecf938addbd779d42877b6ed69d9a985/README.md). These are reference-implementation semantics for this bounded profile, not a claim that DRAT-trim is an infallible normative oracle.

The Rust and C++ checkers preserve unit clauses when a unit deletion is encountered, and their vector-backed clause databases remove only one matching non-unit occurrence. The hosted three-way corpus checks unit deletion and one-of-two duplicate deletion against the pinned binary. Repeated duplicate deletion remains covered by Rust and C++ checker-specific regressions, not by a three-way verdict: the attempted fixture used an already-UNSAT source, and the pinned drat-trim -f run reports s VERIFIED through its initial-UNSAT path without establishing the post-deletion database state. That fixture was therefore removed from cross-checking rather than treating the shortcut as evidence. R25-11 remains pending until the remaining hosted artifacts are inspected.

## Conformance corpus

Include clauses split across lines; multiple clauses on one line; comments/blank lines; CRLF/LF; truncation at each byte boundary; duplicate source clauses and repeated deletions; absent/unit deletions; tautologies; empty source/derived clauses; trailing records after empty; integer extremes; valid RUP, valid RAT, invalid RAT, and mixed sequences.

For each fixture preserve exact bytes, expected verdict from a pinned reference checker, tool version/binary digest, and IMIA result.

## Release rule

Until the parser accepts the declared grammar and differential tests agree with a pinned reference, describe the checker as a restricted text-DRAT prototype, not a general DRAT-compatible verifier.
