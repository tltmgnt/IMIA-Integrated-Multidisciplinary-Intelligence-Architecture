# IMIA-ALR Laboratory Integration — first governed increment

**Implementation status:** software integration primitives added; physical deployment remains blocked.

This increment extends the existing ALR modules. It does not create a second experiment registry, evidence registry, event journal, or TECT-X authority.

## Components

| Component | Implementation | Boundary |
|---|---|---|
| Instrument adapters | `InstrumentAdapter`, `InstrumentAdapterRegistry`, `SimulatedInstrumentAdapter` | Static contract plus synthetic adapter. Registry refuses physical dispatch. No vendor driver or device endpoint is bundled. |
| Laboratory digital twin | `TwinSnapshot`, `TwinVariable`, `advance_digital_twin` | Versioned explicit Euler transition, state bounds, process-noise uncertainty propagation, input and output digests. Caller-supplied model rates are assumptions, not calibrated physics. |
| Experiment scheduling | `ScheduleRequest`, `ExperimentScheduler` | In-memory resource reservation, overlap detection, deterministic ordering, pre-start cancellation. It never starts an instrument and is not a distributed scheduler. |
| Safety interlocks | `InterlockReading`, `InterlockPolicy`, `evaluate_safety_interlocks` | Fail-closed assessment of required channels, freshness, state and bounds. It cannot actuate a hardware interlock or replace a safety-rated circuit. |
| Human authorization | `AuthorizationReceipt`, `AuthorizationReceiptVerifier` | Experiment/plan/scope/time/nonce/key binding, injected trusted signature verifier, in-process one-time consumption. Durable consumption and trusted key lifecycle must be supplied by the host authority. |
| Measurement provenance | `MeasurementProvenance`, `build_measurement_provenance` | Raw-byte digest, sample/experiment/instrument/serial/firmware, calibration and method identifiers, timestamp, unit, uncertainty and prior-record link. Digests do not authenticate the source. |

## Controlled workflow

1. Create and validate the experiment specification using `imia.alr`.
2. Create a versioned digital-twin snapshot and record model assumptions.
3. Reserve declared instruments with the scheduler; resolve conflicts before review.
4. Evaluate safety channels. Missing, stale, tripped, malformed or out-of-range readings yield `STOP_REQUIRED`.
5. Obtain a human authorization receipt bound to the exact experiment and plan digest. Verify its signature through a host-supplied trusted-key verifier and consume it once.
6. Dispatch only through the simulation registry in this increment. A registered physical adapter is deliberately denied at the dispatch boundary.
7. Build measurement provenance from retained raw bytes and metrology metadata. Keep synthetic outputs explicitly distinct from physical observations.
8. Submit resulting evidence to the existing ALR evidence and governance authorities; this module does not promote scientific claims.

## Safety model

Software interlock assessment is not a safety-rated control system. Real deployments must retain independent physical interlocks, hardwired emergency stops, containment, validated device-specific operating envelopes, calibration traceability, access controls, watchdogs, and institutional EHS approval. A network timeout or software exception must never be treated as a safe physical state.

No actuator, pump, heater, laser, robot, sample handler, hazardous material workflow, or laboratory network endpoint is controlled by this increment. High-risk and prohibited work remains outside this software boundary.

## Data integrity and recovery limitations

- Twin and measurement digests detect changes relative to retained digests; they do not authenticate origin or prevent coordinated rewriting.
- Scheduler reservations and consumed authorization IDs are in-memory only. Process restart loses them. Do not use these classes as a production custody or distributed-lock service.
- The authorization signature verifier is injected. Trust-root admission, key rotation/revocation, durable one-time consumption and rollback resistance remain host-governed obligations.
- Raw payloads are represented by a SHA-256 digest; raw bytes must be retained in an access-controlled evidence store under a separately governed retention policy.
- Calibration digest presence is not a calibration certificate verification. Reuse `imia.alr_assurance` for declared calibration metadata checks and add an accredited metrology integration before physical acceptance.
- A digital twin is not a substitute for physical validation, model discrepancy analysis, uncertainty calibration or hardware-in-the-loop testing.

## Verification

Focused tests: `python -m pytest -q tests/test_alr_laboratory_integration.py`.

The suite exercises state bounds and uncertainty propagation, simulator-only adapter dispatch, emergency-stop state, resource conflict and cancellation behavior, missing/stale/tripped/out-of-range interlocks, signature/plan/scope/expiry/replay rejection, and raw-payload/calibration provenance links.

These are software tests. They do not establish hardware safety, instrument accuracy, laboratory accreditation, scientific validity, or independent physical reproduction.

## Next milestones

1. Bind scheduling and authorization consumption to existing durable host services with crash/restart and concurrent-request tests.
2. Add one named instrument vendor adapter only after its model, firmware, command protocol, safety case, and simulator are specified.
3. Validate raw measurement bytes and calibration certificates through trusted external metrology authorities.
4. Add isolated hardware-in-the-loop tests with independent physical interlocks and emergency-stop verification.
5. Map new lab event families into the canonical eventuality taxonomy only through reviewed classification; otherwise persist them as UNCLASSIFIED through the existing event journal.
6. Obtain independent laboratory replication and human domain review before promoting any scientific claim.


## Durable scheduler increment

The follow-on durable scheduler is implemented in `imia.alr_durable_scheduler`
and documented in [ALR Durable Scheduler](ALR_DURABLE_SCHEDULER.md). It reuses
the existing SQLite-backed `ResearchEventStore` and its atomic hash-chained
append rather than introducing another reservation database. Reservations
survive process restart through event replay; optimistic sequence/head checks
and bounded reload/retry prevent conflicting concurrent reservations from
both committing. Idempotency keys protect repeated submissions, and
cancellation is represented as a verifiable append-only event.

The scheduler remains a planning service. It does not dispatch instruments,
reserve vendor-side hardware, consume human authorization receipts, or stop
physical equipment. Event-chain integrity is not external authentication or
scientific truth.
