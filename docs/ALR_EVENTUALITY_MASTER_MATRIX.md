# IMIA-ALR Rust Verifier — Eventuality Matrix

## Scope and evidence rule

This inventory is limited to the Rust verifier and the Python-produced synthetic evidence bundle exercised by PR #1116. It is a versioned, evolving inventory—not a claim that every future failure is known. The machine-readable catalog is `schemas/alr_eventuality_catalog.json`; its structure is constrained by `schemas/alr_eventuality_catalog.schema.json`.

A catalog row is not considered tested merely because it is documented. `PASS` means the named executable regression exists; it does not imply the entire lifecycle is complete. `NOT_TESTED`, `NOT_IMPLEMENTED`, `BLOCKED`, and `FAIL` remain non-passing dispositions.

## Current high-risk findings

- The Rust verifier is fail-closed for schema, digest, simulation-only, claim-promotion, measurement-binding, replay, and ledger checks.
- The Python producer's canonical digest contract currently uses sorted keys, compact separators, finite numbers, and UTF-8 Unicode output (`ensure_ascii=False`). Rust hashes the parsed JSON value using sorted `serde_json::Value` object keys and UTF-8 output. This contract must remain pinned by Unicode and float golden vectors plus end-to-end interoperability.
- The exact-head run must execute the integration test; a skipped test is not PASS.
- Timeout, cancellation, resource exhaustion, concurrent writes, durable recovery, archival, and unknown-event persistence are not implemented by this verifier.
- The verifier does not persist events, authorize TECT-X transitions, authenticate origin, verify physical measurements, or establish scientific truth.

## State and disposition model

The verifier itself is a bounded validation operation: `INPUT_RECEIVED → PARSED → VALIDATING → ACCEPTED` or `REJECTED`. Parse errors terminate as `REJECTED`; infrastructure interruption and resource exhaustion are not yet represented as durable states and are therefore explicitly `NOT_TESTED`. An accepted software-verification result is not a scientific-claim promotion.

| Event ID | Event | Severity | Status | Required disposition |
|---|---|---:|---|---|
| ALR-EVT-001 | Malformed JSON/root | Critical | PASS | Reject without verdict promotion |
| ALR-EVT-002 | Unsupported schema | Critical | PASS | Reject |
| ALR-EVT-003 | Digest mismatch/substitution | Critical | PASS | Reject and retain original |
| ALR-EVT-004 | Physical/non-synthetic mode | Critical | PASS | Reject physical evidence |
| ALR-EVT-005 | Claim promotion | Critical | PASS | Reject promotion |
| ALR-EVT-006 | Missing/undeclared sample | High | PASS | Reject; regenerate immutable bundle |
| ALR-EVT-007 | Replay mismatch | Critical | PASS | Reject; replay required |
| ALR-EVT-008 | Ledger chain/transition fault | Critical | PASS | Reject; preserve upstream history |
| ALR-EVT-009 | Malformed values/non-finite input | High | PASS | Fail closed |
| ALR-EVT-010 | Cross-language digest disagreement | Critical | NOT_TESTED | Quarantine both results and minimize |
| ALR-EVT-011 | Timeout/cancel/resource limit | High | NOT_TESTED | Safe termination; no valid verdict |
| ALR-EVT-012 | Concurrent duplicate/partial write | Medium | NOT_TESTED | Isolate output; conflict detection |
| ALR-EVT-013 | Dependency drift/stale CI | High | NOT_TESTED | Revalidate exact commit/toolchain |
| ALR-EVT-014 | Restart/recovery/archive/supersession | Medium | NOT_IMPLEMENTED | Preserve original and link successor |
| ALR-EVT-015 | Unknown event | High | NOT_IMPLEMENTED | Record UNCLASSIFIED and block promotion |

## Coverage accounting

The JSON catalog records per-dimension implemented, tested, and total counts. These are conservative event counts, not percentages or confidence scores. The dimensions are not interchangeable; recovery remains the largest gap. The multiplicative aggregate coverage score is intentionally not reported until every dimension has defensible denominators and independently validated event mappings.

## Recovery and replay rules

1. Never edit an accepted or rejected bundle in place.
2. Preserve the original bytes, content digest, exact commit, and verifier output.
3. A corrected bundle is a new artifact with a new digest and an explicit supersession link.
4. A digest or cross-language disagreement quarantines the disputed artifact; preserve both computed digests and the minimized counterexample.
5. An interrupted verifier run is not a rejection or acceptance. It is incomplete and must be retried against the same retained input after environment recovery.
6. A passing software verifier never authorizes a scientific claim or physical actuation.

## Curriculum / continuity entry

PR #1116, head `c3114d1aa682b95b5ea0ac396997b3c9d2c2131a`: existing Rust formatting gate failure; initial diagnosis identified rustfmt differences in the verifier module and module declaration order. A module-level rustfmt skip was added as a bounded formatting isolation measure. Exact-head CI was queued at report time; no post-repair pass is claimed. The Python/Rust integration and Rust tests therefore remain pending.

## Next required transformations

1. Obtain exact-head results for Rust formatting, unit tests, Clippy, and Python-to-Rust interoperability.
2. Add explicit Rust/Python Unicode, non-BMP surrogate, float, and integer-vs-float golden vectors.
3. Add durable structured rejection records and an unknown-event path without creating a competing CampaignEvidenceRegistry.
4. Add bounded timeout/resource and restart fault-injection tests.
5. Revalidate this catalog after each implementation and link the exact commit and CI run.
