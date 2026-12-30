# IMIA ALR Durable Scheduler — Eventuality Matrix

**Scope:** durable reservation scheduling over the existing `ResearchEventStore`. This is a bounded, evolving local inventory, not a claim to enumerate every future failure or a replacement for the canonical UEE taxonomy.

The machine-readable catalog is `schemas/alr_durable_scheduler_eventualities.json`; its contract is `schemas/alr_durable_scheduler_eventualities.schema.json`. IDs `ALR-SCHED-###` are component-local and do not acquire canonical taxonomy authority.

## State and evidence boundaries

The implemented planning lifecycle is reservation creation and cancellation, reconstructed from the append-only journal. It is not a full physical experiment lifecycle. A reservation is not an authorization receipt, instrument dispatch, physical safety determination, verified measurement, independent reproduction, or governed scientific claim.

The existing authorities remain authoritative: `ResearchEventStore` for durable session events, `CampaignEvidenceRegistry` for independent-reproduction records and dependencies, and TECT-X for evidence-state governance. Do not introduce parallel registries.

## Event inventory

| ID | Event | Severity | Current disposition | Executable reference |
|---|---|---|---|---|
| ALR-SCHED-001 | Malformed or invalid scheduling request | high | NOT_TESTED | tests/test_alr_durable_scheduler.py::test_new_reservation_must_start_in_the_future |
| ALR-SCHED-002 | Unknown or unrecognized scheduler event | critical | NOT_TESTED | tests/test_alr_durable_scheduler.py::test_unknown_event_type_in_verified_scheduler_stream_is_quarantined |
| ALR-SCHED-003 | Broken event-store chain or inconsistent persisted history | critical | NOT_TESTED | tests/test_alr_durable_scheduler.py::test_actual_persisted_event_tampering_is_quarantined_read_only |
| ALR-SCHED-004 | Duplicate experiment identifier | high | NOT_TESTED | tests/test_alr_durable_scheduler.py::test_experiment_id_cannot_be_reserved_twice_with_new_key |
| ALR-SCHED-005 | Retry with same idempotency key and same request | high | NOT_TESTED | tests/test_alr_durable_scheduler.py::test_idempotent_replay_returns_same_reservation_after_restart |
| ALR-SCHED-006 | Idempotency key reused for different request | critical | NOT_TESTED | tests/test_alr_durable_scheduler.py::test_idempotency_key_cannot_be_reused_for_different_request |
| ALR-SCHED-007 | Overlapping instrument reservation | critical | NOT_TESTED | tests/test_alr_durable_scheduler.py::test_durable_scheduler_rejects_overlapping_instrument_reservation |
| ALR-SCHED-008 | Concurrent stale-head append or duplicate operation | critical | NOT_TESTED | tests/test_alr_durable_scheduler.py::test_two_concurrent_schedulers_cannot_reserve_same_resource_slot |
| ALR-SCHED-009 | Cancellation before reservation start | high | NOT_TESTED | tests/test_alr_durable_scheduler.py::test_cancellation_is_durable_and_only_before_start |
| ALR-SCHED-010 | Cancellation at or after reservation start | critical | NOT_TESTED | tests/test_alr_durable_scheduler.py::test_cannot_cancel_at_or_after_reservation_start |
| ALR-SCHED-011 | Cancellation event missing actor, reason, or timestamp | critical | NOT_TESTED | tests/test_alr_durable_scheduler.py::test_replay_quarantines_cancellation_missing_required_provenance |
| ALR-SCHED-012 | Process restart and reservation replay | high | NOT_TESTED | tests/test_alr_durable_scheduler.py::test_reservations_survive_scheduler_and_store_reopen |
| ALR-SCHED-013 | Cross-laboratory session isolation | critical | NOT_TESTED | tests/test_alr_durable_scheduler.py::test_lab_sessions_are_isolated_by_lab_id |
| ALR-SCHED-014 | Storage unavailable, disk full, lock timeout, or resource exhaustion | critical | NOT_IMPLEMENTED | Not implemented |
| ALR-SCHED-015 | Schema migration or unsupported persisted schema version | high | NOT_TESTED | tests/test_research_event_store.py |
| ALR-SCHED-016 | Authorization receipt replay, trust-root rotation, or revocation | critical | NOT_IMPLEMENTED | Not implemented |
| ALR-SCHED-017 | Operator-directed recovery, replay, supersession, and archival | high | NOT_IMPLEMENTED | Not implemented |
| ALR-SCHED-018 | Attempted physical dispatch or unsafe actuator transition | critical | NOT_IMPLEMENTED | Not implemented |\n| ALR-SCHED-019 | CI failure with no jobs, checks, or actionable logs | critical | BLOCKED | Workflow observability evidence required |

## Required event record

Each occurrence must retain its local event ID/type, experiment and claim references when applicable, timestamp, source component, input and artifact digests, previous/proposed state, evidence references, verification status, severity, recovery action, governance decision, exact commit, and curriculum reference. Event-store append-only semantics preserve prior records; recovery must append linked successors, never rewrite history.

## Coverage interpretation

The catalog's six dimensions are detection, classification, handling, evidence, recovery, and governance. Its current counts are **accepted exact-head evidence counts**, not estimates of source-code presence. They remain zero until exact-head CI and the relevant test evidence are attached. All per-event assessments are `not_assessed`; no dimension is silently promoted to `verified`.

## Explicitly blocked eventualities

Storage exhaustion and lock-timeout fault injection; durable one-time authorization consumption; trust-root rotation/revocation; operator-controlled recovery and supersession; retention/archival; and physical actuator safety remain unimplemented or blocked. A successful scheduler test cannot satisfy these obligations.

## Acceptance

A catalog row is not covered because it is documented. Promotion to `PASS` requires an executable test reference and passing exact-head evidence. `NOT_IMPLEMENTED`, `NOT_TESTED`, `FAIL`, `BLOCKED`, and justified `NOT_APPLICABLE` remain explicit dispositions. Any newly observed event not represented here must be preserved as unclassified pending review.
