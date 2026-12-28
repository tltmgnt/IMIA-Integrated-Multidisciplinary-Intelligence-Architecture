# E18 eventualities matrix

Target: PR #1006, bounded text-DRAT conformance against pinned DRAT-trim.
Current repaired branch head at this update: `a3b6bf07fc860f0bebefe38e273d88dfe6645b47`. The initial failed head was `eac5cc79fff972953b84cfe49c752f45dccef7ad`. All status claims below are explicitly tied to the initial run unless otherwise stated; repaired-head checks are pending.

| ID | Requirement | Scenario | Expected | Method | Actual | Evidence | Status | Remaining obligation |
|---|---|---|---|---|---|---|---|---|
| E18-01 | Pinned reference identity | Reference build | Exact pinned commit | Git checkout and HEAD assertion | Passed in initial run | Run 52353678624, job 161927517287 | PASS | Repeat on repaired head |
| E18-02 | Strict C++ build | Warnings enabled | Compile succeeds | C++17 strict flags, -Werror | Passed in initial run | Same job | PASS | Repeat on repaired head |
| E18-03 | C++ sanitizer fixtures | ASan/UBSan | Self-test passes | Sanitizer job | Passed in initial run | Job 161927517905 | PASS | Repeat on repaired head |
| E18-04 | Rust/C++ differential | Seven existing fixtures | Matching expected verdicts | differential.py | Passed in initial run | Job 161927517287 log | PASS | Repeat on repaired head |
| E18-05 | E17 pinned reference corpus | Seven cases | Three-way expected verdicts | reference_differential.py | Passed in initial run | Job 161927517287 log | PASS | Repeat on repaired head |
| E18-06 | E18 profile corpus | Thirteen fixtures | Three-way expected verdicts | profile_conformance.py | Runner terminated with exit 143 before per-case output | Job 161927517287 log | INCONCLUSIVE | Re-run repaired bounded harness |
| E18-07 | Per-process bounded execution | Any checker stalls | Fail with named timeout, not indefinite wait | 20-second subprocess timeout | Implemented, not yet executed | Repaired script | PENDING | Exact-head CI |
| E18-08 | Per-case progress visibility | Long corpus | Each verdict flushed | Print with flush=True | Implemented, not yet executed | Repaired script | PENDING | Exact-head CI |
| E18-09 | Single Rust build | Thirteen Rust checks | Reuse built executable | target/debug/imia-cnf | Implemented, not yet executed | Repaired script/workflow | PENDING | Confirm executable path in CI |
| E18-10 | Evidence integrity | Completed corpus | All case and binary hashes recorded | JSON manifest and artifact | Not produced for initial interrupted run | Workflow artifact step | PENDING | Inspect new artifact |
| E18-11 | Independent reproduction | Separate environment | Same pinned reference and verdicts | Clean independent run | Not started | — | NOT STARTED | Run after CI |
| E18-12 | Governance | Final PR state | No merge without authorization | PR inspection | PR open/draft | PR #1006 | PASS | Keep draft until obligations complete |

Status semantics: PASS means observed evidence exists for the stated commit; PENDING means implemented but not yet executed; INCONCLUSIVE means execution did not produce a verdict; NOT STARTED means no execution evidence exists. A previous commit's pass is not evidence for the repaired head.
