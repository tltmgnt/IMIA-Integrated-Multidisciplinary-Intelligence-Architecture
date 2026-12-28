# DRAT Failure-Injection and Adversarial Test Plan

## Objective

Show that malformed, adversarial, incomplete, and resource-intensive inputs fail safely and never produce a false VERIFIED_UNSAT result.

| Family | Injection | Expected behavior | Evidence |
|---|---|---|---|
| Source identity | Mutate one CNF byte after digest capture | Reject hash mismatch | Mutation test and hashes |
| Header | Wrong counts, negative counts, overflow | INVALID_INPUT | Parser tests |
| Literal | Zero in body, out-of-range, i64 extremes, malformed token | Structured rejection | Boundary tests |
| Framing | Multiline clause, same-line clauses, truncated stream | Accept valid grammar; reject truncation | Grammar corpus |
| RUP | Remove required unit; permute propagation order | Correct semantic verdict | Oracle/property tests |
| RAT | Omit opposite-pivot clause; corrupt resolvent/pivot | Reject invalid candidate | RAT tests |
| Deletion | Absent, reordered, duplicate, or unit deletion | Match pinned profile | Reference comparison |
| State | Invalid addition followed by empty clause | Reject; no partial mutation | Atomicity regression |
| Terminal | Omit empty clause; append records after it | Incomplete if absent; post-empty per profile | Terminal tests |
| Resource | Huge clause, many steps, pathological RAT database | RESOURCE_LIMIT or bounded completion | Time/memory report |
| Runtime | Random bytes, invalid UTF-8, malformed integers | No panic; structured error | Fuzz corpus |
| Differential | Same exact bytes to IMIA, drat-trim, rate | Same verdict or documented profile difference | Pinned manifest |

## Fuzzing protocol

1. Seed minimal valid RUP, valid RAT, invalid RAT, deletion, empty-clause, and parser-boundary fixtures.
2. Mutate bytes and tokens; retain every crash, timeout, disagreement, and false-acceptance candidate.
3. Minimize each failure while preserving its classification.
4. Convert each minimized case into a permanent regression fixture.
5. Record toolchain, commit SHA, command, timeout, exit code, stdout/stderr hashes, and input hashes.

## Acceptance thresholds

- Zero panics on the declared bounded adversarial corpus.
- Zero false-positive acceptances against the independent reference corpus.
- Every resource cutoff returns a non-success terminal state.
- Every discrepancy is fixed or explicitly excluded by a versioned profile with rationale.
- Report fuzz duration and corpus size. No discovered bug is not a proof of correctness.
