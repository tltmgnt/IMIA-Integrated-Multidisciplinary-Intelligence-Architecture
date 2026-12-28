# E24 eventualities matrix

| ID | Eventuality | Required behavior | Evidence | Status |
|---|---|---|---|---|
| E24-01 | Valid positive control | All three checkers accept | E19 artifact: 9-case E24 report | VERIFIED |
| E24-02 | Satisfiable formula with empty-clause proof | All three reject | E19 artifact | VERIFIED |
| E24-03 | Invalid unit derivation | All three reject | E19 artifact | VERIFIED |
| E24-04 | Invalid addition on satisfiable source | All three reject | E19 artifact | VERIFIED |
| E24-05 | Out-of-range literal | Reject or fail closed | E19 artifact | VERIFIED |
| E24-06 | Missing terminator / malformed token | Reject or fail closed | E19 artifact | VERIFIED |
| E24-07 | CNF corruption from UNSAT to SAT | All three reject retained proof | E19 artifact | VERIFIED |
| E24-08 | Timeout / ambiguous reference output | Inconclusive; campaign fails | Fail-closed harness behavior; no timeout in this run | VERIFIED BY IMPLEMENTATION; NOT EXERCISED |
| E24-09 | Exact-commit hosted execution | Fresh runner succeeds | [E19 run #52370594144](https://github.com/tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture/actions/runs/52370594144), head `834d0f560213f2ee5cba7585fdaf3b97ddd7eb51` | VERIFIED |
| E24-10 | Evidence integrity | Hashes and artifact independently inspected | Artifact #18082855401; workflow evidence and manifest validation steps succeeded | VERIFIED |

## Implementation

- Merged PR: [#1013](https://github.com/tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture/pull/1013)
- Merge commit: `ba4775beabf94c14d636ba9bea48985ccb5543d2`
- Branch: `research/e24-adversarial-proof-validation`
- Harness: `tests/drat17/adversarial_proof_validation.py`
- Unit tests: `tests/drat17/test_adversarial_proof_validation.py`
- Evidence: `build/e19/e24-adversarial-proof-validation.json`
- Reference: pinned DRAT-trim commit `2e3b2dc0ecf938addbd779d42877b6ed69d9a985`

## Assurance boundary

E24 is complete for the declared finite nine-case corpus and exact hosted run. It is not exhaustive parser fuzzing, a proof of checker correctness, unrestricted DRAT compatibility, formal verification, or a P-versus-NP result. Main-branch workflow checks outside the E24 reproduction workflow are separately tracked and are not implied to pass by this E24 evidence.
