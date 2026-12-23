# IMIA Milestone 38 — Autonomous Experimental Execution Monitoring & Evidence Acquisition Ω

## Purpose

M38 records supplied execution events and raw-observation metadata against an
explicitly selected M37 design. It does not operate instruments, verify external
artifact bytes, establish protocol compliance, perform statistical analysis,
or accept scientific findings.

## Workflow

1. Validate the M37 report and confirm an eligible design was explicitly selected.
2. Require an authorization record with approver, scope, timestamp, approved
   status, and documented ethics-review disposition.
3. Record a single execution-start event and ordered subsequent events.
4. Ingest observation metadata only when the submitter attests to ACTUAL origin
   and supplies a source-artifact reference and SHA-256 digest.
5. Preserve protocol deviations and instrument calibration records.
6. Optionally record completion; completion requires at least one submitted
   observation and must be the final event.
7. Bind the execution report to the M37 plan and selected design with SHA-256.
8. Store the report in an append-only, hash-linked SQLite ledger.

## Event types

- EXECUTION_STARTED
- OBSERVATION_RECORDED
- PROTOCOL_DEVIATION
- INSTRUMENT_CALIBRATED
- EXECUTION_COMPLETED

## Evidence and governance boundaries

- Execution authorization is recorded, not independently authenticated.
- ACTUAL origin is a submitter attestation, not proof of measurement authenticity.
- Artifact references and SHA-256 values are recorded, not fetched or independently verified.
- Raw observations remain PENDING_SOURCE_AND_MEASUREMENT_VERIFICATION.
- A completed run remains COMPLETED_PENDING_REVIEW.
- No finding, causal claim, or hypothesis update is accepted.
- Simulated and synthetic data cannot be submitted as actual observations.

## Files

- src/imia/experimental_execution_monitoring.py
- tests/test_experimental_execution_monitoring.py
- docs/EXPERIMENTAL_EXECUTION_MONITORING.md

## Validation

The test suite contains 20 unit tests. They are authored for repository CI;
their execution status must be read from the M38 pull-request checks. No test
pass is claimed by this document.
