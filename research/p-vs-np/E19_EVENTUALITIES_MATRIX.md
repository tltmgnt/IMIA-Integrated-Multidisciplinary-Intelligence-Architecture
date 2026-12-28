# E19 eventualities matrix

Target: independently reproduce E17/E18 bounded text-DRAT differential outcomes on a fresh hosted runner.

| ID | Requirement | Evidence required | Status |
|---|---|---|---|
| E19-01 | Fresh execution environment | Ubuntu 24.04 hosted-runner metadata and unique workflow run ID | IMPLEMENTED; PENDING RUN |
| E19-02 | Immutable target identity | Summary target SHA equals explicitly requested commit | IMPLEMENTED; PENDING RUN |
| E19-03 | Independent Rust build | Release build from checked-out source | IMPLEMENTED; PENDING RUN |
| E19-04 | Independent C++17 build | Strict warning build and self-test | IMPLEMENTED; PENDING RUN |
| E19-05 | Pinned reference identity | DRAT-trim checkout HEAD equals 2e3b2dc0ecf938addbd779d42877b6ed69d9a985 | IMPLEMENTED; PENDING RUN |
| E19-06 | E17 reproduction | Eight cases, zero failures | PENDING |
| E19-07 | E18 reproduction | Thirteen cases, zero failures | PENDING |
| E19-08 | Evidence completeness | Environment, reference, both manifests, summary, SHA256SUMS uploaded | IMPLEMENTED; PENDING RUN |
| E19-09 | Independent reproduction boundary | Explicitly distinguish clean environment from independent implementation | DOCUMENTED |

## Implementation

- Workflow: `.github/workflows/e19-independent-drat-reproduction.yml`
- Protocol: `research/p-vs-np/E19_INDEPENDENT_DRAT_REPRODUCTION.md`
- Branch: `assurance/e19-independent-drat-reproduction`
- Initial workflow commit: `8de4c0ba189a76af26f0755cbf905dfba88e2fb9`
- Protocol commit: `5696939b96d6638d04459b4df5a90225904e5d00`

## Governance

Do not mark E19 reproduced until a successful workflow run on a fresh hosted runner produces an artifact that has been downloaded, inspected, and hashed. A green workflow alone is not enough: inspect target SHA, all 21 case outcomes, reference commit, and artifact contents. This experiment reuses the same implementations and corpus, so it is independent environment reproduction, not independent implementation or formal proof. No P-versus-NP conclusion follows.
