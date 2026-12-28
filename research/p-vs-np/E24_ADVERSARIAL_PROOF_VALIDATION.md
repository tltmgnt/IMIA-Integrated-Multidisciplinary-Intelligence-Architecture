# E24 — adversarial SAT/proof validation

**Status:** implementation committed; hosted differential validation pending.

## Objective

Exercise the bounded text-DRAT verification path with one known-valid control and adversarial invalid inputs. Run every case through Rust, the independent C++17 checker, and pinned DRAT-trim.

## Corpus

- Valid UNSAT formula/proof positive control.
- Empty-clause proof against a satisfiable formula.
- Invalid unit derivation against a satisfiable formula.
- Proof missing its final empty clause.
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

## Assurance boundary

This is a finite adversarial corpus for the declared bounded text-DRAT profile. It is not exhaustive parser fuzzing, a proof of checker correctness, unrestricted DRAT compatibility, formal verification, or a P-versus-NP result.
