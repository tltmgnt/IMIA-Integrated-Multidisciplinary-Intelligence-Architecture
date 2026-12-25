# W26.15 — Content-addressed reproduction execution evidence

**Implementation:** Execution-evidence record and verifier added; external-run capture contract only.  
**Validation:** Pending exact-head CI. No independent execution is claimed by this implementation.

## Gap addressed

W26.14 defines a reproducibility package but intentionally does not execute it. A separate runner needs a way to preserve and verify what it actually captured, including unsuccessful runs and raw output bytes. W26.15 adds a deterministic evidence record over caller-captured process metadata and output payloads.

## Contract

`create_execution_evidence(...)` binds:
- W26.14 package digest, release/manifest/evaluation/environment-lock digests and declared command context;
- offset-aware start/completion timestamps and process exit code;
- stdout and stderr byte counts and SHA-256 digests;
- each named output artifact's byte count and SHA-256 digest;
- caller-declared reproducer, affiliation and machine description;
- one of `exact_reproduction`, `discrepancy`, `process_failed` or `completed_unassessed`.

The verifier recomputes the record digest and all raw payload digests, and checks package/evaluation binding. Failed process runs are retained as failures rather than silently discarded. Exact reproduction requires a zero exit code and a reproduced evaluation digest matching the package's expected evaluation digest. A mismatch requires a discrepancy summary.

## Required use

1. Verify the W26.14 package against the evaluation report, frozen manifest and artifact bytes before execution.
2. Execute the declared argv in a separately provisioned environment using an independently managed runner.
3. Preserve stdout, stderr and every output artifact as raw bytes outside this record.
4. Create the evidence record from those captured bytes and actual runner observations.
5. Retain the raw bytes and record together; verify them before issuing a W26.13 reproduction receipt.

## Boundaries

This module does not launch subprocesses, provision or sandbox environments, authenticate timestamps, machine identity, reproducer identity or affiliation, or prove reviewer independence. All execution metadata is caller-declared. The record's digest detects subsequent changes; it does not prove who created the record or that the described process actually ran. Output hashes do not validate measurements or establish scientific truth. A successful exit is not automatically an exact reproduction; the evaluated result digest must match.

## Tests

The regression tests cover exact digest matching, raw stdout/stderr/output tampering, failed process preservation, discrepancy requirements, invalid timestamps and exit codes, record mutation and package mismatch. These are software-contract tests, not independent empirical reproduction.
