# Module 14.5 — Independent Reproduction Execution and Replay Evidence

**Status: IMPLEMENTED — EXACT-HEAD HOSTED CI VERIFIED**

## Objective

Execute a declared reproduction command in a fresh temporary working directory, bind its result to a pinned source revision and input digest, capture bounded output/failure metadata, and append a replay receipt to the existing ResearchEventStore.

## Implementation

- `src/imia/replay_execution.py` provides `execute_reproduction` and `record_replay_result`.
- Commands are argv sequences executed with `shell=False`; no shell interpolation is performed.
- Each run gets a fresh temporary directory and a read-only materialized input file.
- A bounded wall-clock timeout is enforced. POSIX runs additionally receive output-file-size and open-file-descriptor limits; timeout cleanup kills the process group.
- The receipt records source commit, input/output/stderr digests, exit status, output sizes, expected-output comparison, declared implementation/operator/environment identifiers, and a non-secret environment fingerprint.
- Same run ID + same receipt is idempotent; changed content under the same run ID fails closed.
- Every receipt explicitly records no claim transition, no evidence promotion, and TECT-X review required.

## Status semantics

| Status | Meaning |
|---|---|
| COMPLETED | Exit code zero and no expected-output mismatch |
| EXIT_NONZERO | Process returned a nonzero exit code |
| TIMEOUT | Wall-clock limit expired; process group was terminated on POSIX |
| OUTPUT_LIMIT_EXCEEDED | A captured stream reached its configured cap, or the OS reported a file-size-limit termination; classification is conservative at the exact boundary |
| OUTPUT_MISMATCH | Successful process output digest differed from the expected digest |

## Security and assurance boundary

This is a process runner, **not** a hostile-code sandbox. It does not isolate network access, filesystem access beyond its temporary working directory, memory, syscalls, privileges, or child processes on non-POSIX systems. Use a separately managed container/VM sandbox for untrusted workloads. The environment fingerprint records platform/runtime and environment variable names, not complete dependency closure or secret values.

Operator, implementation and environment identifiers are caller-declared metadata. Distinct strings do not authenticate identity or prove organizational independence. A successful run establishes only that this runner observed a bounded process execution and captured its output at the declared revision/input. It does not establish scientific correctness, a theorem, or P vs NP.

The event store persists digests and metadata, not full stdout/stderr bytes. Callers must retain the returned byte artifacts in an access-controlled artifact store if full diagnostics are required. The receipt does not automatically enter CampaignEvidenceRegistry or authorize TECT-X promotion.

## Regression coverage

Tests cover successful execution, input/output digest agreement, nonzero exit, timeout, output mismatch, output limits, invalid filename/provenance, idempotent receipt persistence, conflicting run IDs, and invalid source revisions.

## Acceptance gates

1. Focused and existing ResearchEventStore/recovery tests pass at the exact PR head.
2. Ruff and relevant CI workflows pass at the exact PR head.
3. Failure cases retain explicit statuses and do not promote evidence.
4. Independent clean-checkout reproduction of this test suite is recorded separately.
5. Any external sandbox, dependency lock, authenticated operator identity, and full artifact retention remain separate future integrations.

No P-vs-NP theorem or scientific-truth claim is made.


## Verification record

The implementation was merged through PR #1045. The follow-up CI selection correction was merged through PR #1046. The final PR #1046 head was `7857b9f6df96ac570bb14e65c6e867af61ebd865`; all 11 reported pull-request workflows completed successfully at that exact head, including both jobs in the Universal Eventuality Registry workflow (`registry-contract` and `rust-assurance`). The TECT lifecycle and ApprovalRegistry suites were included in the registry-contract test command by PR #1046.

This is hosted CI evidence for the repository's configured test and assurance jobs. It is not an independently reproduced clean-checkout run by a separate operator, and it does not change the security or scientific-assurance limitations above.
