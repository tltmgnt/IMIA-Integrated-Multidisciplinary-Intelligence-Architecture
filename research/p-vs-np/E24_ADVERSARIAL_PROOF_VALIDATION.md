# E24 — adversarial SAT/proof validation

**Status:** implementation committed; hosted differential validation pending.

## Objective

Exercise the bounded text-DRAT verification path with one known-valid control and adversarial invalid inputs. Run every case through Rust, the independent C++17 checker, and pinned DRAT-trim.

## Corpus

- Valid UNSAT formula/proof positive control.
- Empty-clause proof against a satisfiable formula.
- Invalid unit derivation against a satisfiable formula.
- Invalid addition on a satisfiable source (a valid prefix of a refutation is not mislabeled as an invalid derivation).
- Out-of-range proof literal.
- Missing record terminator.
- Non-integer proof token.
- CNF changed from UNSAT to SAT while retaining the proof.
- Proof truncated mid-record.

## Acceptance

- All three checkers accept the positive control.
- All three checkers reject every negative case.
- Timeouts and ambiguous reference output are inconclusive and fail closed.
- Evidence records input SHA-256, byte count, expected and actual verdicts, exit codes, and bounded output tails.
- Pinned reference checkout identity is verified.
- Exact-commit hosted workflow succeeds and the uploaded artifact is inspected.

## Diagnostic correction\n\nThe first hosted run exposed a reference-semantics mismatch: DRAT-trim in forward-check mode can report a valid derivation prefix as `s VERIFIED` even when that prefix does not contain the terminal empty clause. Rust and C++ enforce the complete-refutation condition. E24 therefore must not use a valid prefix as a negative differential case. The corrected corpus uses an invalid addition on a satisfiable source, and classifies DRAT-trim `s DERIVATION` as a rejected/non-refutation outcome rather than an ambiguous verdict. This preserves the distinction between derivation validity and a completed UNSAT refutation.\n\n## Assurance boundary

This is a finite adversarial corpus for the declared bounded text-DRAT profile. It is not exhaustive parser fuzzing, a proof of checker correctness, unrestricted DRAT compatibility, formal verification, or a P-versus-NP result.
