# E25 eventualities matrix

**Status:** generator/metric vertical slice implemented; E25-01 through E25-03 await hosted CI. Remaining rows pending implementation and evidence.

| ID | Eventuality | Required behavior | Evidence | Status |
|---|---|---|---|---|
| E25-01 | Deterministic generator replay | Same family, parameters, seed produce byte-identical CNF | Rust unit replay test and SHA-256 assertion; pending hosted execution | IMPLEMENTED; PENDING CI |
| E25-02 | Generator malformed parameters | Reject invalid ranges and arithmetic overflow without panic | Rust boundary tests and bounded parameter validation; pending hosted execution | IMPLEMENTED; PENDING CI |
| E25-03 | Formula metric consistency | Counts/histogram match parsed CNF bytes | Rust DIMACS round-trip and metric recomputation tests; pending hosted execution | IMPLEMENTED; PENDING CI |
| E25-04 | Solver invocation safety | argv-based invocation; no shell interpolation | Process adapter tests | PENDING |
| E25-05 | Wall-time timeout | Kill/reap child and classify TIMEOUT, not SAT/UNSAT | Timeout integration test | PENDING |
| E25-06 | Memory/resource cap | Enforce where supported; record unsupported status otherwise | Platform-specific test/evidence | PENDING |
| E25-07 | Exit/signal ambiguity | Distinguish nonzero exit, signal, malformed output, timeout, truncation, and UNKNOWN without promoting solver text to verified evidence | Typed Rust classifier and adversarial unit tests added; exact-head hosted execution pending | IMPLEMENTED; PENDING CI |
| E25-08 | SAT witness validation | Validate assignment against exact CNF bytes | Rust checker evidence | PENDING |
| E25-09 | UNSAT proof validation | Require independently checked proof; reject status-only UNSAT | DRAT verifier integration | PENDING |
| E25-10 | Artifact integrity | Hash and byte count every retained input/output | Manifest self-test | PENDING |
| E25-11 | Missing/corrupt artifacts | Fail closed; no evidence promotion | Tampering tests | PENDING |
| E25-12 | Measurement limitations | Unsupported peak-memory metrics remain null with reason | Platform contract tests | PENDING |
| E25-13 | Censored observations | Timeouts remain separate from completed runtimes | Aggregation tests | PENDING |
| E25-14 | Independent reproduction | Regenerate cases and validate evidence on fresh runner | Hosted replay artifact | PENDING |
| E25-15 | Claim boundary | No asymptotic or P-vs-NP conclusion from finite data | Report schema and review | PENDING |

## Governance

No E25 case is complete based on implementation alone. Completion requires tests and retained evidence at the exact reviewed commit. Solver outcomes are untrusted until independently validated. No PR is to be merged without explicit authorization.


## E25-07 scoped solver termination and output classification

The Rust `e25_status` module classifies process termination separately from solver-reported status. It distinguishes normal exit codes, Unix signal termination (including core-dump flag), unknown termination, timeout, truncated output, malformed status records, and the three conventional solver-reported statuses. A reported SAT result still requires exact-CNF assignment verification; a reported UNSAT result still requires an independently checked proof. Neither status is promoted by this classifier.

| Stable ID | Condition | Required disposition | Regression coverage |
|---|---|---|---|
| E25-07-01 | Exit code is nonzero | NON_ZERO_EXIT with exact code; ignore status text | Added |
| E25-07-02 | Process terminates by signal | SIGNAL with signal number and core-dump flag on Unix | Added for typed classifier; OS extraction needs hosted Unix verification |
| E25-07-03 | Exit status cannot be decoded | UNKNOWN_TERMINATION | Added |
| E25-07-04 | Output is invalid UTF-8, missing/duplicate/unsupported status, or contains unexpected records | MALFORMED_OUTPUT with typed reason | Added |
| E25-07-05 | Process deadline expires | TIMEOUT; no solver status promotion | Added |
| E25-07-06 | Output capture is truncated | OUTPUT_TRUNCATED; do not parse partial bytes | Added |
| E25-07-07 | Exit zero and SAT status reported | REPORTED_SAT only; witness verification remains E25-08 | Added |
| E25-07-08 | Exit zero and UNSAT status reported | REPORTED_UNSAT_UNVERIFIED only; DRAT verification remains E25-09 | Added |
| E25-07-09 | Exit zero and UNKNOWN status reported | REPORTED_UNKNOWN | Added |

All added tests remain NOT TESTED until exact-head hosted CI executes. No E25-07 completion claim is made from source presence alone.


### E25-07 exact-head repair evidence

The first hosted run on `80748304fe362a1d96bb3b7cbcf3fe8eb60b9081` exposed two independent source-gate defects: rustfmt differences in the added regression tests and a non-exhaustive guarded match over `ProcessTermination::Exited`. The same compile defect prevented the Rust CNF workflow, Lean-to-Rust bridge, and dependent Rust differential/reproduction steps from reaching their intended checks. The C++ DRAT self-test itself passed before the differential stopped at Rust compilation; no DRAT semantic disagreement was established.

Repair commit: `ed6e3a06da874885e37b857cc384d8ee7bbff142`. The classifier now explicitly handles exit code zero and all other integer exit codes, and its test module is formatted. Added boundary-code tests and a Unix signal decoding test. Exact-head hosted verification remains pending. Do not change any E25 status to VERIFIED until those runs complete.

Module 12 boundary: E25-07 covers detection/classification only. Registry mapping, dispatch authorization, durable event evidence, TECT-X governance, recovery, and six-dimensional lifecycle coverage remain separate obligations.


### E25-07 follow-on regression coverage — commit `50fb0784e31a4425c98eac84316baac589f8178d`

The classifier now exposes `classify_exit_status` to preserve native `ExitStatus` signal information, and tests normal exit, nonzero exit, signal termination, missing status values, unexpected output records, abnormal-termination precedence, and integer boundary exit codes. The existing E25-04/E25-05 runner result types remain unchanged. These tests are authored; the current-head hosted workflow result is still required before marking them passed.