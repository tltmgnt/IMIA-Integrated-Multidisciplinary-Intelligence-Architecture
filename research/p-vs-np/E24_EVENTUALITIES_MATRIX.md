# E24 eventualities matrix

| ID | Eventuality | Required behavior | Evidence | Status |
|---|---|---|---|---|
| E24-01 | Valid positive control | All three checkers accept | Recorded control verdicts | IMPLEMENTED; PENDING CI |
| E24-02 | Satisfiable formula with empty-clause proof | All three reject | SAT negative case | IMPLEMENTED; PENDING CI |
| E24-03 | Invalid unit derivation | All three reject | Semantic negative case | IMPLEMENTED; PENDING CI |
| E24-04 | Invalid addition on satisfiable source | All three reject | Semantic negative case | IMPLEMENTED; PENDING CI |
| E24-05 | Out-of-range literal | Reject or fail closed | Parser-boundary case | IMPLEMENTED; PENDING CI |
| E24-06 | Missing terminator / malformed token | Reject or fail closed | Syntax-boundary cases | IMPLEMENTED; PENDING CI |
| E24-07 | CNF corruption from UNSAT to SAT | All three reject retained proof | Formula mutation case | IMPLEMENTED; PENDING CI |
| E24-08 | Timeout / ambiguous reference output | Inconclusive; campaign fails | Per-checker status | IMPLEMENTED; PENDING CI |
| E24-09 | Exact-commit hosted execution | Fresh runner succeeds | Workflow run | PENDING |
| E24-10 | Evidence integrity | Hashes and artifact independently inspected | E19 SHA-256 manifest | PENDING |

## Implementation

- Branch: research/e24-adversarial-proof-validation
- Harness: tests/drat17/adversarial_proof_validation.py
- Unit tests: tests/drat17/test_adversarial_proof_validation.py
- Evidence: build/e19/e24-adversarial-proof-validation.json
- Reference: pinned DRAT-trim commit 2e3b2dc0ecf938addbd779d42877b6ed69d9a985

## Governance

Do not mark E24 complete until the exact-commit hosted run passes and the downloaded evidence artifact is inspected. Any checker disagreement is a failure requiring diagnosis, not a majority vote.
