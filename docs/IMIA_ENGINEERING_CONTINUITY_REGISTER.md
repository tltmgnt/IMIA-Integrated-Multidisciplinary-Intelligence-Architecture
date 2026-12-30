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

## PR #1183 — Ω∞ deliverable expansion and exact-head recheck (APPENDED; VERIFICATION BLOCKED)

- **Exact branch head at append:** `fbe10d13341f6d8ed38e068786ed2eb80750d954`; PR remains open, base `979ff8a7024e60710367222536d605238f34b8f2), mergeable reported true at inspection.
- **Additional deliverables:** `schemas/alr_scheduler_event.schema.json`; `docs/ALR_DURABLE_SCHEDULER_STATE_TRANSITIONS.md`; `docs/ALR_DURABLE_SCHEDULER_EVENT_COVERAGE_REQUIREMENTS.md`; `docs/ALR_DURABLE_SCHEDULER_FAILURE_INJECTION_PLAN.md`; `docs/ALR_DURABLE_SCHEDULER_RECOVERY_AND_REPLAY.md`; `docs/ALR_DURABLE_SCHEDULER_EVENTUALITY_ACCEPTANCE_TESTS.md`.
- **Executable schema regression:** `tests/test_alr_durable_scheduler_catalog.py` now checks the event envelope schema and rejects cancellation events missing actor provenance. The ALR focused workflow path filter includes the new schema and documentation so pull-request changes trigger the focused validation.
- **Latest workflow observation:** at head `fbe10d13341f6d8ed38e068786ed2eb80750d954`, Universal Eventuality Registry run `52845800781` concluded failure. GitHub returned `total_count: 0` and an empty jobs array for that run; commit check-runs endpoint returned zero checks. The failure's cause is therefore UNKNOWN / NOT ACTIONABLE. No ALR focused, full-suite, lint, Rust, or assurance result is promoted to pass.
- **TGA-Ω delta:** documentation and schema completeness improved; the event-envelope schema is now explicitly linked to an executable test. Structural gaps remain for durable authorization, hardware dispatch, and operator recovery. Evidence and verification gaps remain dominant because no repaired-head CI job evidence is available. The jobless-workflow failure adds a new event class: workflow conclusion without observable jobs/checks/logs.
- **Coverage:** all 18 eventualities remain NOT_TESTED or NOT_IMPLEMENTED; all six dimensions remain at 0 accepted exact-head evidence / 18 catalogued events. This is a conservative evidence count, not source implementation coverage.
- **Next action:** obtain a real, inspectable Actions job for this exact head or repair the workflow/run observability path; then execute the focused Python suite, CNF regressions, Rust formatting/tests/build/clippy, full pytest and applicable assurance gates. Only then bind evidence digests to catalog rows.

## PR #1183 — Final recheck after curriculum append (BLOCKED / NO ACTIONABLE JOB RECORDS)

- **Exact current head:** `e79315da4d4afdf8995d35a852269245906c8fc1`; base `979ff8a7024e60710367222536d605238f34b8f2`; compare reports 81 commits ahead, 0 behind; PR open.
- **Latest observed workflow:** ALR focused tests run `52845914012`, conclusion `failure`, head matches exactly. GitHub jobs endpoint returned `total_count: 0`, and commit check-runs returned `total_count: 0`. Cause remains unknown; no job-level logs can be inspected. This is not a test failure diagnosis and not a pass.
- **Continuity artifacts:** cumulative curriculum and this register now record the state-transition/event-schema/recovery deliverables and the jobless workflow event.
- **Disposition:** keep open and unmerged. Do not infer tests passed or failed at assertion level. Exact-head verification is BLOCKED pending a workflow run that exposes job/check records.

## PR #1183 — ALR-SCHED-019 jobless workflow eventuality (BLOCKED)

- **New stable event:** `ALR-SCHED-019` — a workflow run reports failure but exposes no jobs, checks, or actionable logs. It is critical, status `BLOCKED`, and has no executable test reference yet. Root cause remains unknown.
- **Evidence:** run `52845914012` at head `e79315da4d4afdf8995d35a852269245906c8fc1` concluded failure; jobs endpoint returned `total_count: 0`; commit check-runs returned zero. Do not conflate this with a test assertion failure.
- **Catalog update:** 19 events; each of six coverage denominators is 19 and each accepted exact-head evidence numerator remains 0. Updated catalog, matrix, schema validation assertion, coverage requirements, and acceptance mapping.
- **Residual risk:** no actionable exact-head CI result; no repaired-head test or build result; independent reproduction not performed. Scheduler remains planning-only.
- **Next action:** restore GitHub Actions job/check observability for the PR head and execute focused ALR tests, full pytest, CNF tests, Rust verifier checks, and applicable assurance gates. Keep PR open and unmerged until evidence is available.
