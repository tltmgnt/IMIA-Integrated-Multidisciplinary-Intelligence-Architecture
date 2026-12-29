# IMIA-ALR Ω Runtime Assurance

This milestone adds software-level runtime assurance primitives. It does not
claim instrument validation, laboratory safety certification, or physical
closed-loop control.

## 1. Adapter conformance

`validate_adapter_contract(adapter)` checks the declared execution mode,
adapter identity/version, and presence of `execute`, `health_check`, and
`emergency_stop`. It is static: it does not call any adapter method or contact
a device. A conformant Python object is not thereby a safe or validated driver.

## 2. Measurement provenance and calibration

A `Measurement` links a value and uncertainty to a sample, instrument,
calibration identifier, capture timestamp, unit, and source-record identifier.
A `CalibrationCertificate` binds the instrument and calibration ID to a
validity interval, status, method, and named approver.

`validate_measurement` checks required fields, finite values, non-negative
uncertainty, declared sample membership, timestamp ordering, calibration
identity, status, and validity at the measurement timestamp. The result
`PROVENANCE_VALIDATED` means only that declared metadata passed these checks.
It does not authenticate the raw data, instrument, approver, or calibration
process, and it does not establish accuracy.

## 3. Monitoring and fail-safe disposition

`evaluate_monitoring_reading` checks freshness, finite sensor values,
declared metric bounds, and interlock state. Any fault produces
`STOP_REQUIRED`. The function reports a required response but deliberately
does not issue hardware commands. Real deployments must connect independent,
hardware-enforced interlocks and emergency stops; software monitoring cannot
be the sole safety mechanism.

## 4. Execution state machine

Allowed states and transitions:

```text
CREATED -> PREFLIGHT -> READY -> RUNNING
                         RUNNING -> PAUSED -> RUNNING
                         RUNNING -> COMPLETED
                         RUNNING/PAUSED -> FAILED or ABORTED
CREATED/PREFLIGHT/READY -> ABORTED
PREFLIGHT -> FAILED
```

Terminal states cannot resume. Each transition requires a reason and actor
label and is recorded in a hash-linked ledger. The ledger detects inconsistent
or modified retained events; it is not an authenticated, tamper-proof audit
service.

## 5. Verification

Run `pytest tests/test_alr_assurance.py`. Tests exercise valid and invalid
calibration metadata, sample binding, uncertainty constraints, static adapter
conformance, stale/out-of-range/interlock monitoring, guarded transitions,
terminal-state behavior, and ledger tamper detection.

## 6. Explicit limitations

No instrument driver, robot, physical interlock, emergency-stop circuit,
calibration authority integration, signed operator identity, secure append-only
storage, real-time scheduler, or hardware-in-the-loop test rig is supplied.
Before any physical adapter is considered, require device-specific hazard
analysis, validated calibration and traceability procedures, adapter
conformance tests against a simulator, independent interlock verification,
hardware-in-the-loop testing, and institutional approval.
