# E22 eventualities matrix

| ID | Requirement | Evidence | Status |
|---|---|---|---|
| E22-01 | Deterministic seeded generation | Seed and case index recorded for every generated case | IMPLEMENTED; PENDING CI |
| E22-02 | Six bounded text-DRAT case families | Valid terminal, valid trailing, incomplete, non-RUP, out-of-range, malformed | IMPLEMENTED; PENDING CI |
| E22-03 | Three-way differential execution | Rust, C++17, pinned DRAT-trim invoked for every case | IMPLEMENTED; PENDING CI |
| E22-04 | Case-level integrity | CNF/proof SHA-256, expected verdict, observed verdicts and output tails | IMPLEMENTED; PENDING CI |
| E22-05 | Fail-closed disagreement handling | Timeout, inconclusive, disagreement, or expected mismatch fails the harness | IMPLEMENTED; PENDING CI |
| E22-06 | Hosted execution | Exact-head fresh-runner workflow succeeds | PENDING |
| E22-07 | Artifact inspection | E22 JSON and SHA256SUMS independently verified | PENDING |

## Implementation

- Branch: `assurance/e22-drat-differential-fuzz`
- Harness: `tests/drat17/differential_fuzz.py`
- Workflow: `.github/workflows/e19-independent-drat-reproduction.yml`
- Default campaign: 192 cases (six families × 32 cases), seed `20261228`.

## Governance

Do not mark E22 complete until hosted exact-head execution and artifact inspection pass. Finite seeded fuzzing is supplemental differential evidence, not a proof of checker correctness or equivalence.
