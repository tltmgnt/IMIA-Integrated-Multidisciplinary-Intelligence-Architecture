# ALR Durable Scheduler — Eventuality Acceptance Tests

The executable references are in `tests/test_alr_durable_scheduler.py` and `tests/test_alr_durable_scheduler_catalog.py`. This document maps test intent; it does not certify a pass.

| Requirement | Test / evidence | Expected invariant | Status |
|---|---|---|---|
| Valid request and future boundary | `test_new_reservation_must_start_in_the_future` | Invalid start does not append | NOT_TESTED |
| Unknown event | `test_unknown_event_type_in_verified_scheduler_stream_is_quarantined` | Fail closed on unclassified type | NOT_TESTED |
| Persisted tampering | `test_actual_persisted_event_tampering_is_quarantined_read_only` | Detect tamper; preserve history | NOT_TESTED |
| Duplicate identity | `test_experiment_id_cannot_be_reserved_twice_with_new_key` | No duplicate reservation | NOT_TESTED |
| Idempotent retry | `test_idempotent_replay_returns_same_reservation_after_restart` | Same key/digest returns same result | NOT_TESTED |
| Key misuse | `test_idempotency_key_cannot_be_reused_for_different_request` | Reject conflicting replay | NOT_TESTED |
| Resource overlap | `test_durable_scheduler_rejects_overlapping_instrument_reservation` | No overlapping slot | NOT_TESTED |
| Concurrency | `test_two_concurrent_schedulers_cannot_reserve_same_resource_slot` | Single committed reservation | NOT_TESTED |
| Cancellation boundary | `test_cannot_cancel_at_or_after_reservation_start` | Reject at/after start | NOT_TESTED |
| Cancellation provenance | `test_replay_quarantines_cancellation_missing_required_provenance` | Reject incomplete event | NOT_TESTED |
| Restart | `test_reservations_survive_scheduler_and_store_reopen` | Deterministic replay | NOT_TESTED |
| Lab isolation | `test_lab_sessions_are_isolated_by_lab_id` | No cross-lab leakage | NOT_TESTED |
| Catalog schema and no false PASS | `test_durable_scheduler_eventuality_catalog_matches_schema_and_preserves_unverified_status` | Invalid promotion rejected | NOT_TESTED |

Exact-head CI is unavailable as actionable evidence at the latest observed head; therefore none of these rows is promoted to PASS here.

| CI observability | Run `52845914012` and successor run records | No false PASS when jobs/checks/logs are absent | BLOCKED |
