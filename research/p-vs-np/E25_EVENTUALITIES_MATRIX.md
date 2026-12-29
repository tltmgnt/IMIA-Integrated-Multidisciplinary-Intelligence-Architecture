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

## E25-06 scoped eventuality matrix

The following component-level events refine E25-06 without creating a competing global event registry. They are scoped to `rust/imia-cnf/src/e25_isolated.rs`. A test listed as present is not PASS until it runs successfully on the exact reviewed head.

| Stable ID | Trigger / precondition | Required behavior and transition | Evidence / failure response / recovery | Test and current disposition |
|---|---|---|---|---|
| E25-06-01 | Any configured rlimit is zero | Reject before spawn; remain INVALID | Preserve rejected configuration and diagnostic; correct configuration in a new attempt | Zero-limit unit test present; NOT TESTED on current head |
| E25-06-02 | A resource value cannot fit platform `rlim_t` | Reject before spawn; INVALID | Preserve value and conversion diagnostic; no child starts | Conversion guard implemented; boundary test NOT IMPLEMENTED |
| E25-06-03 | Child spawn or pre-exec `setpgid`/`setrlimit` fails | Return spawn error; no outcome promotion | Preserve OS error; retry only as a new linked attempt after environment/config correction | Failure injection NOT IMPLEMENTED |
| E25-06-04 | Child exceeds cumulative CPU rlimit | Preserve non-success exit/signal; never interpret as SAT/UNSAT | Capture exit/signal and elapsed time; classify resource outcome at adapter boundary | CPU-limit test present; exact-head run PENDING |
| E25-06-05 | Child address space exceeds `RLIMIT_AS` | OS rejects allocation; preserve solver failure | Capture stderr/exit evidence; rerun only with declared new resource envelope | Effective-limit inspection test present; allocation-failure test NOT IMPLEMENTED |
| E25-06-06 | Child attempts a file larger than `RLIMIT_FSIZE` | OS enforces file-size ceiling | Preserve signal/diagnostics; inspect only in isolated temp directory | Effective-limit inspection test present; write-over-limit test NOT IMPLEMENTED |
| E25-06-07 | Child exceeds `RLIMIT_NOFILE` | OS rejects additional descriptors | Preserve exit/diagnostics; no automatic limit escalation | Effective-limit inspection test present; descriptor-exhaustion test NOT IMPLEMENTED |
| E25-06-08 | Direct child exceeds wall-clock deadline | Kill complete process group and reap direct child; TIMEOUT | Preserve partial output and timeout flag; linked retry only under explicit policy | Existing timeout path; exact-head test pending |
| E25-06-09 | Retained stdout/stderr reaches configured cap | Continue draining, retain only cap, mark truncation | Preserve retained bytes and truncation flags; never parse truncated output as complete evidence | Independent stream-cap test present; exact-head run PENDING |
| E25-06-10 | Descendant retains stdout/stderr pipe after direct child exits | Apply shared pipe-drain deadline, then kill in-group descendants; TIMEOUT | Preserve partial output and timeout evidence; investigate process escape separately | Descendant-held-pipe test present; exact-head run PENDING |
| E25-06-11 | Stdin write or output drain returns I/O error / worker disconnects | Return explicit I/O error after group cleanup; no silent success | Preserve partial captured bytes where available; retry as a new attempt | Stdin broken-pipe regression added; exact-head run PENDING |
| E25-06-12 | Child calls `setsid` or otherwise escapes process group | Do not claim containment | Quarantine hostile execution; stronger cgroup/namespace/seccomp supervisor required | Known residual risk; NOT IMPLEMENTED |
| E25-06-13 | Target platform is not Linux | Return explicit unsupported-platform error | Record platform and unsupported disposition; do not silently fall back to weaker runner | Non-Linux branch compiled only when target CI is configured; NOT TESTED |
| E25-06-14 | Missing pipe handle or internal worker panic | Fail closed and clean up child/group | Missing stdout/stderr/stdin handles now trigger process-group kill and direct-child reap before returning an explicit error; worker panic/disconnect remains an explicit error path | Missing-pipe cleanup implemented but fault-injection NOT TESTED; worker-panic injection NOT IMPLEMENTED |
| E25-06-15 | Concurrent isolated invocations | Each child receives its own process group and resource envelope | Bind result to invocation identity; no cross-run evidence sharing | Concurrency stress test NOT IMPLEMENTED |

### E25-06 acceptance gate

- Formatting, all-target Rust tests, and Clippy with `-D warnings` must pass on the exact PR head.
- CPU, AS, FSIZE and NOFILE settings must be observed in the child; resource-exhaustion behavior must be tested separately before claiming each enforcement path verified.
- Stdin/output worker errors must remain observable and trigger safe cleanup.
- Descendant-held pipe behavior must terminate within the shared deadline.
- Non-Linux behavior and process-group escape limitations must remain explicit.
- No solver result is verified SAT/UNSAT by this process runner; witness/certificate verification remains downstream.
- Independent reproduction and TECT-X governance remain pending.


### E25-06 exact-head CI update — PR #1030

The PR-head-associated checks for branch head `22dae260d35ce0c1c60d23162d302c1993e5eaa6` completed successfully:
- Rust CNF tests and lint, run `52418380991` / job `162147726306`: formatting, tests, and Clippy all passed.
- Lean-generated CNF fixture bridge, run `52418381022` / job `162147726843`: Lean fixture exporter build and Rust fixture validation passed.
- Universal Eventuality Registry, run `52418380994`: registry contract and Rust assurance passed, including ResearchEventStore ingest bridge, Rust unit tests/Clippy, CNF input-integrity runtime tests/lint, and assessment CLI bridge.
- E19 fresh-hosted DRAT reproduction, run `52418381014` / job `162147726317`: passed its Rust/C++/pinned-reference reproduction, adversarial validator, manifest validation, and artifact upload. This is E19 DRAT reproduction, not E25-06 runner reproduction.
- C++17 strict/differential and sanitizer checks passed (run `52418381029`); Lean equivalence and related fixture checks passed.

These checks establish that the previously authored E25-06 regression suite ran successfully in the Rust CNF workflow. They do not close unimplemented coverage: rlim_t boundary test, setrlimit/pre-exec fault injection, actual AS/FSIZE/NOFILE exhaustion (unless separately exercised by dedicated tests), worker panic, non-Linux compilation, process-group escape, concurrency stress, durable per-invocation event persistence, or TECT-X authorization. Keep those dispositions unchanged until dedicated evidence exists.

Two push-triggered workflows for the same head (`ci.yml` run `52418377210`, `curriculum-evidence.yml` run `52418378773`) concluded failure but exposed no job records through the available GitHub API. Treat these as unresolved workflow-level failures, not as passed checks or diagnosed source defects. PR-associated checks above passed. A Copilot check was still in progress at last check. Acceptance remains conditional on resolving the no-job push workflow failures and reviewing final check completion.


### E25-06 lifecycle race repair — commit `f73249fe8ad5e19784f6e74e64d05377b23a4ba8`

- Replaced the normal-completion `Child::try_wait()` polling path with Linux `waitid(WNOWAIT)` observation. The direct child remains unreaped while the process-group kill is delivered, then `Child::wait()` reaps it.
- Added a regression that observes an exited child repeatedly before reaping and confirms its final exit status.
- This closes the identified group-leader PID/process-group reuse window in the E25-06-08 normal-completion cleanup sequence; it does not prevent descendants from deliberately escaping their process group.
- **Evidence status:** IMPLEMENTED; exact-head rustfmt, tests, Clippy, and independent reproduction are NOT YET VERIFIED. Do not mark this row PASS until the new head has hosted evidence.


### E25-06 merge and verification status — PR #1030

- PR #1030 was merged into `main` at `e48bb13640c2fcae19795a66d92332cdb074e03b` after integrating the branch with the current main head.
- Exact merge-commit workflow runs and commit status contexts are not exposed in the current connected status view.
- The immediately preceding branch push workflows `52419438661` and `52419440449` failed at workflow level with zero jobs exposed. Rerun attempts were rejected by GitHub (`403: This workflow run cannot be retried`). Root cause remains UNKNOWN; this is neither a source-test failure diagnosis nor a passing result.
- E25-06 tests remain IMPLEMENTED / NOT VERIFIED at the merge commit. Resource-exhaustion fault injection, pre-exec failure injection, worker panic, non-Linux compile, concurrency stress, process-group escape containment, durable event persistence, TECT-X authorization, and independent E25-06 reproduction remain outstanding. Module 12 remains IN PROGRESS.
