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
| Deletions | Ordered operation on active clause database; absent and unit deletions ignored in the selected DRAT-trim profile | Absent deletion is a no-op; unit deletion must also be a no-op; duplicate clauses retain multiset multiplicity |
| Absent deletion | Match pinned reference behavior | Current code treats as no-op; retain only with fixture |
| Duplicate literals | Reject/normalize/preserve per selected profile | Current code rejects |
| Tautological clauses | Define source and proof treatment | Current code rejects |
| Empty clause | Valid derived terminal clause | Current code requires final empty addition |
| Post-empty records | Ignore only if selected profile says so | Current code stops after empty clause |
| Binary/compressed variants | Explicitly unsupported unless separately implemented | Current parser is UTF-8 text-only |
| Literal range | Bound by DIMACS variables and safe integer conversion | Range check exists |

## Critical input distinction

The DRAT-trim documentation distinguishes the input formula as a multiset of clauses from the ordered sequence of proof operations. Clause identity and active-database multiplicity must not be conflated. Deletion must remove the correct occurrence under the chosen profile.

## Selected deletion profile (DRAT-trim compatibility)\n\nThe IMIA plain-text checker follows the documented DRAT-trim profile for deletion: an absent clause deletion is ignored, a present unit-clause deletion is ignored, and a present non-unit deletion removes one matching occurrence. The active DIMACS database is a multiset; duplicate source clauses are retained and each non-unit deletion removes one occurrence. The `DratReport` separately counts absent deletions and ignored unit deletions. This is a compatibility choice, not a claim that every DRAT checker uses identical unit-deletion semantics.\n\n## Conformance corpus

Include clauses split across lines; multiple clauses on one line; comments/blank lines; CRLF/LF; truncation at each byte boundary; duplicate source clauses and repeated deletions; absent/unit deletions; duplicate source-clause multiplicity; tautologies; empty source/derived clauses; trailing records after empty; integer extremes; valid RUP, valid RAT, invalid RAT, and mixed sequences.

For each fixture preserve exact bytes, expected verdict from a pinned reference checker, tool version/binary digest, and IMIA result.

## Release rule

Until the parser accepts the declared grammar and differential tests agree with a pinned reference, describe the checker as a restricted text-DRAT prototype, not a general DRAT-compatible verifier.
