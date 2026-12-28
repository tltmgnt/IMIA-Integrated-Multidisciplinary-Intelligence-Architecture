# E21 eventualities matrix

| ID | Requirement | Evidence | Status |
|---|---|---|---|
| E21-01 | Strict E17/E18 schema and count validation | Reusable validator checks schema, 8/13 case counts, unique names | IMPLEMENTED; PENDING CI |
| E21-02 | Three-checker expected-verdict validation | Every Rust/C++17/DRAT-trim result checked against expected outcome | IMPLEMENTED; PENDING CI |
| E21-03 | Pinned reference identity | Exact pinned commit checked in both evidence files | IMPLEMENTED; PENDING CI |
| E21-04 | Manifest integrity | Reject malformed/duplicate/self entries, missing files, and digest mismatch | IMPLEMENTED; PENDING CI |
| E21-05 | Adversarial mutation suite | Seven evidence mutations and three manifest attacks rejected; valid baseline accepted | IMPLEMENTED; PENDING CI |
| E21-06 | Exact-head hosted execution | Fresh-runner workflow completes all checks | PENDING |
| E21-07 | Downloaded artifact inspection | Verify archive digest, internal manifest and case-level evidence | PENDING |

## Implementation

- Branch: `assurance/e21-adversarial-evidence-validation`
- Validator: `tests/drat17/validate_reproduction_evidence.py`
- Workflow: `.github/workflows/e19-independent-drat-reproduction.yml`
- Protocol: `research/p-vs-np/E21_ADVERSARIAL_EVIDENCE_VALIDATION.md`

## Governance

Do not mark E21 complete until the exact PR-head workflow and artifact inspection pass. E21 is evidence-pipeline assurance over a finite declared corpus, not a new independent DRAT checker or formal proof.
