# E23 eventualities matrix

| ID | Requirement | Evidence | Status |
|---|---|---|---|
| E23-01 | Deterministic transformation generation | Seeded variable bijections and sign flips | IMPLEMENTED; PENDING CI |
| E23-02 | Semantics-preserving CNF transformations | Clause and literal permutations; whitespace and line-ending changes | IMPLEMENTED; PENDING CI |
| E23-03 | Proof transformation consistency | Variable/sign map applied to every proof literal | IMPLEMENTED; PENDING CI |
| E23-04 | Three-way differential execution | Rust, C++17, pinned DRAT-trim on every transformed pair | IMPLEMENTED; PENDING CI |
| E23-05 | Fail-closed acceptance | Any non-acceptance, timeout, or inconclusive result fails | IMPLEMENTED; PENDING CI |
| E23-06 | Hosted exact-commit run | Fresh-hosted-runner workflow succeeds | PENDING |
| E23-07 | Artifact integrity | E23 evidence and SHA-256 manifest independently inspected | PENDING |
| E23-08 | Proof tokenization integrity | Regression test requires every proof record to end in a separate zero token and all preceding literals to remain within the declared variable range | IMPLEMENTED; HOSTED VALIDATION PENDING |\n| E23-09 | Reference whitespace compatibility | TAB-separated proof record is retained as an explicit known divergence; excluded from shared-profile positive corpus, not discarded | IMPLEMENTED; HOSTED VALIDATION PENDING |

## Implementation

- Branch: `assurance/e23-drat-metamorphic-invariance`
- Harness: `tests/drat17/metamorphic_drat.py`
- Unit tests: `tests/drat17/test_metamorphic_drat.py`
- Workflow: `.github/workflows/e19-independent-drat-reproduction.yml`
- Default campaign: 128 cases, seed `20261229`.

## Failure and repair history

The first hosted campaign produced 97 failures. Artifact inspection identified a generator defect: optional omission of the separator before the terminating `0` concatenated a unit literal with the terminator (for example, `-1` + `0` became `-10`). This was malformed DIMACS proof data, not a checker disagreement. The generator now varies space and repeated-space separators in the shared-profile corpus. Artifact inspection of the next run found a second issue: pinned DRAT-trim rejects TAB between proof tokens while both IMIA checkers accept it. This is preserved as E23-DIV-01, a minimized known reference-profile limitation, and excluded from the three-way positive corpus rather than silently normalized. The unit test checks token boundaries, literal bounds, and absence of TAB in the common-profile generator. The original failed artifact remains preserved in workflow history; the corrected run must independently establish the new result.

## Governance

Do not mark E23 complete until exact-commit hosted execution and artifact inspection pass. This finite metamorphic campaign supplements E17/E18 differential evidence and E22 seeded fuzzing; it does not prove checker equivalence or any P-versus-NP claim.
