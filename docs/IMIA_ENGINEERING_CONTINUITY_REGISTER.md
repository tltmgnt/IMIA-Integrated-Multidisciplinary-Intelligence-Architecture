# IMIA Engineering Continuity Register

This register preserves engineering failures, repair hypotheses, evidence status, and reusable lessons across PRs. Entries are append-only; a later repair does not erase an earlier failure. It is not the CampaignEvidenceRegistry and does not authorize evidence-state promotion.

## PR #1183 — Durable ALR scheduler / IMIA Ω∞

- **Repository:** `tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture`
- **PR:** [#1183](https://github.com/tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture/pull/1183)
- **Branch:** `feat/imia-alr-durable-scheduler`
- **Initial inspected head:** `8d9cf10504d0682e181def1ec701e76266fc2fff`
- **Current implementation head at entry:** `67686c1baab3bd4ebe6abede37b7e515cf02bff8`
- **Original failure:** M51 full-suite run `52834532459`, job `163552404786`; focused M51 test passed, full pytest had 2,936 passed, 42 skipped, 3 failed.
- **Root causes:** one scheduler test fixture did not actually exercise the cancellation boundary (+13h reservation, +1h attempted cancellation); two CNF invalid-artifact tests required the diagnostic to include the content-addressed policy phrase.
- **Rejected hypothesis:** do not reorder or weaken production cancellation checks based on the failing test. The fixture was wrong, not the scheduler time guard.
- **Implementation:** corrected fixture; replay validates cancellation event ID, reason, actor, timezone-aware timestamp, pre-start condition, prior digest, and resulting digest; invalid semantic history is quarantined read-only; cancellation metadata is exposed after replay; CNF diagnostic aligned with test contract; actual stored-event mutation fault injection added.
- **Files:** `src/imia/alr_durable_scheduler.py`, `tests/test_alr_durable_scheduler.py`, `src/imia/cnf_event_handlers.py`, `tests/test_cnf_event_handlers.py`, `.github/workflows/alr-tests.yml`, scheduler eventuality catalog/schema/matrix, cumulative curriculum.
- **Event inventory:** 18 scheduler-local events in `schemas/alr_durable_scheduler_eventualities.json`; schema at `schemas/alr_durable_scheduler_eventualities.schema.json`; matrix at `docs/ALR_DURABLE_SCHEDULER_EVENTUALITY_MATRIX.md`. All event dimension assessments remain `not_assessed`; accepted exact-head evidence counts remain 0.
- **Verification status:** baseline failure is diagnosed. Latest push workflow run for repaired branch reported failure with zero jobs; retry was rejected by GitHub because no jobs were retryable. Repaired-head exact CI, test, lint, and build status: BLOCKED / NOT VERIFIED. Do not infer pass.
- **Independent reproduction:** NOT PERFORMED. Formal proof: NOT PROVIDED. Physical laboratory validation: NOT PERFORMED.
- **Remaining gaps:** durable authorization receipt consumption, trust-root rotation/revocation, storage exhaustion/lock-timeout fault injection, operator recovery and supersession, retention/archival, instrument-vendor drivers, hardware-in-the-loop interlocks, and independent laboratory replication.
- **Reusable lessons:** (1) a regression test must place its fixture on the exact boundary it asserts; (2) test a rejected append separately from actual persisted-byte tampering; (3) event hash-chain validity does not imply semantic event validity; (4) replay must validate event-specific fields and transition preconditions; (5) aggregate CI failure needs step-level logs before attributing a cause; (6) no event dimension becomes verified without exact-commit evidence.
- **Disposition:** implementation committed; PR open and unmerged; acceptance blocked pending actionable exact-head CI evidence.

## Next highest-priority action

Obtain an actionable run for the exact current PR head, inspect the ALR focused suite and full pytest logs, repair any newly demonstrated failures, and only then update the catalog's six coverage dimensions with exact commit-bound evidence. Do not authorize physical execution from scheduler status.
