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

## PR #1227 — ResearchOS Ω∞ action retry eventuality repair (VALIDATION PENDING)

- **Repository / PR:** `tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture`, PR #1227, branch `researchos/auditable-action-retry-attempts`.
- **Baseline exact head:** `8b04003ad285a22044d25fba89c8ea597f82597d`; merge candidate `16175213a286eedaf483bc5f54c4ca420b9b513c`.
- **Observed failure:** ResearchOS acceptance run `53007044870` failed at the full test step. Log reported 3,267 passed, 43 skipped, 1 failed. The new repeated-retry test expected `ACTION_COMPLETED.attempt_number`, but implementation did not persist it. Ruff passed. M51 equivalence run `53007044751` focused tests passed (11), full suite failed on the same test.
- **Root cause:** the retry test asserted a completion-attempt provenance field that the event contract did not yet record. A second uncovered gap was that malformed adapter results raised without a durable uncertain-outcome event.
- **Correction implemented:** completion records now include attempt number; adapter result validation failures append ACTION_OUTCOME_UNKNOWN with failure stage and exception class; retry startup validates contiguous unique intent attempt numbers and exact intent/outcome identity correspondence.
- **Adversarial tests added:** multiple different adapter failures followed by success; malformed adapter result then restart; hard process interruption after durable intent; duplicate attempt number; mismatched/orphan outcome identity; corrupted ResearchEventStore fail-closed behavior; local eventuality catalog/schema validation.
- **Failed hypothesis retained:** reusing one in-memory TECT Controller across retries does not model a process restart. The corrected test reconstructs a fresh workflow/controller while retaining the same persistent ResearchEventStore.
- **New component overlay:** RVO-001–RVO-009 catalog and schema; event coverage, recovery/replay, state-transition, failure-injection and acceptance documents updated. Local IDs remain UNCLASSIFIED pending canonical taxonomy review.
- **Status at append:** source and tests changed; exact-head workflows have not yet validated the latest revision. All RVO dimensions remain NOT_TESTED for implemented rows and NOT_IMPLEMENTED for adapter-capability/unknown-event runtime rows; canonical classification remains NOT_IMPLEMENTED. Independent reproduction and Lean refinement proof not performed.
- **Residual risks:** cross-process external side-effect safety still depends on adapter atomic idempotency; manual reconciliation for adapters without it is documented but not enforced by a host adapter capability registry. Runtime UNCLASSIFIED-event emission is not yet connected. No mathematical claim is verified.
- **Next:** validate latest exact PR head with focused acceptance and full suite; inspect logs for every failure; then recompute six-dimensional coverage and update this entry with exact head/run evidence. Keep PR open until acceptance gates pass.


## PR #1227 — Ω∞ adversarial retry-ledger expansion (EXACT-HEAD VALIDATION PENDING)

- **Repository / branch / PR:** `tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture`; `researchos/auditable-action-retry-attempts`; [PR #1227](https://github.com/tltmgnt/IMIA-Integrated-Multidisciplinary-Intelligence-Architecture/pull/1227).
- **Source head before this continuity append:** `9c731058acd027cdc29062d8686be8399edddc8f`; base `dbf995564e36231777d4593b6b028c8b70b093f5).
- **Baseline failed evidence retained:** ResearchOS acceptance run `53007044870` at the earlier merge candidate failed: Ruff passed; full pytest reported 3,267 passed, 43 skipped, 1 failed. Failure was a KeyError because ACTION_COMPLETED omitted attempt_number, while the new test expected it. The same test caused the M51 full-suite failure; its focused 11 tests passed.
- **Failed repair hypothesis retained:** reusing the same in-memory TECT Controller across repeated workflow calls was not a valid process-restart simulation. The regression now constructs a fresh workflow/controller per attempt and shares only the persistent ResearchEventStore.
- **Corrected implementation:** ACTION_COMPLETED records now include attempt_number; adapter exceptions and malformed/noncanonical results produce ACTION_OUTCOME_UNKNOWN with failure stage and exception class; retry startup validates contiguous unique attempt numbers, intent/outcome identity correspondence, and idempotency-key continuity. Corrupt event-store history blocks before adapter execution.
- **Adversarial regression cases:** different consecutive exception classes; malformed adapter result; process interruption after intent; duplicate attempt number; mismatched/orphan outcome identity; corrupted event-store row; idempotency-key drift; local catalog/schema validation.
- **Ω∞ deliverables:** local RVO-001–RVO-009 JSON overlay and Draft 2020-12 schema; updates to eventuality master matrix, coverage requirements, failure-injection plan, recovery/replay plan, state-transition model, acceptance tests, M1–M12 implementation doc, and continuity register. The existing canonical E001–E160 registry is not modified; local IDs remain UNCLASSIFIED pending taxonomy authority.
- **Coverage disposition:** RVO-001–RVO-007 are implemented but NOT_TESTED pending exact-head evidence across all six dimensions. Classification is NOT_IMPLEMENTED for all local IDs. RVO-008 (enforced adapter capability contract) and RVO-009 (runtime unknown-event recorder) remain NOT_IMPLEMENTED. No PASS or positive CΩ is claimed.
- **Exact-head CI at time of source-head inspection:** PR-event workflows were queued on the preceding head; they are stale after this append. Earlier branch-push workflow runs concluded failure but exposed zero jobs, so their cause is UNKNOWN and they are not treated as assertion failures or passes. New exact-head PR runs are required.
- **Assurance boundaries:** at-least-once adapter invocation only; exactly-once effects depend on adapter atomic idempotency. TECT remains UNDER_REVIEW. Independent reproduction and formal Lean refinement proof are NOT PERFORMED. No mathematical claim is verified.
- **Next action:** inspect the newly triggered exact-head ResearchOS acceptance, Eventuality catalog validation, M1–M12 curriculum acceptance and repository-wide required workflows; repair any failures before merge. Keep PR open and unmerged until all required exact-head gates pass.


### PR #1227 addendum — legacy attempt-history compatibility

- **Source head before this addendum:** `dc0d648ca4968f33aca9a0b5e30c34fe930c310c`.
- **New eventuality discovered:** sessions created before per-attempt numbering contain legacy intent and outcome records with the original per-event atomic identities and no `attempt_number`. Treating only legacy intent as attempt 1 would have blocked recovery when a legacy outcome record was also present.
- **Correction:** accept only the exact pre-upgrade intent/outcome identity forms, infer the single legacy attempt as 1, require the same stable idempotency key, and resume as attempt 2 without rewriting history. Ambiguous or malformed legacy records remain blocked.
- **Regression tests:** legacy intent/outcome pair resumes as attempt 2; lone legacy intent also resumes as attempt 2.
- **Catalog:** added RVO-010 for legacy attempt-history migration. The local overlay now contains ten event classes. RVO-001–RVO-007 and RVO-010 remain NOT_TESTED pending exact-head CI; classification remains NOT_IMPLEMENTED. RVO-008 and RVO-009 remain NOT_IMPLEMENTED.
- **Validation:** exact head after this source change was `dc0d648ca4968f33aca9a0b5e30c34fe930c310c`; 14 PR checks were queued when inspected. No result is promoted from an earlier head.


## PR increment — Host-enforced adapter capabilities and unclassified runtime events

- **Branch:** `researchos/adapter-capability-unclassified-event-recorder`; based on main commit `43d10821a168777ab81eaa8184c4b93e04a45140`.
- **Prior accepted increment:** PR #1227 merged after all 14 exact-head workflows completed successfully at `96111761b1494b4c84e84e23bf976269101bb1b7`.
- **New implementation:** require a versioned adapter capability descriptor and a host-controlled verifier returning exactly `True`; require atomic idempotency and original-result replay; revalidate on every attempt/restart; fail closed on verifier exceptions, rejection, missing capability, or descriptor drift before adapter invocation.
- **New runtime recorder:** append raw unclassified event evidence with source, diagnostic, exact commit SHA, optional artifact digest, prior/proposed state, and explicitly untrusted host observation time. Any session with such an observation is blocked from dependent execution. Storage failure surfaces an evidence-loss block.
- **Ω∞ overlay:** expand local RVO catalog to RVO-001–RVO-012. RVO-008/009 now have executable focused test references; RVO-011 covers adapter capability drift/attestation rejection; RVO-012 covers failure to durably record unknown events. All classifications remain UNCLASSIFIED and no coverage is promoted to PASS before exact-head CI.
- **Security limitation:** a host verifier is an authorization gate, not proof of adapter behavior. Adapter conformance requires separate contract testing and operational audit. A plain capability declaration is not accepted as authority.
- **Validation:** implementation and regression tests committed to the feature branch; exact-head workflow results pending. Independent reproduction and formal refinement proof not performed. No theorem or scientific-truth claim is made.


### PR #1229 addendum — exact-head failures retained and repairs (VALIDATION PENDING)

- **Initial exact PR head:** `6e923433a013273042dfd457f7a3974f02358e9d`.
- **Full-suite run:** run `53020125069`, job `164170996822`; Ruff passed. Pytest reported 3,271 passed, 43 skipped, 22 failed. All 22 failures shared one root cause: the literal capability schema identifier was mistakenly treated as a Python type in descriptor validation. Corrected by validating the schema value separately from the required field types in commit `46fa352a9675166610a42dac06f6763d021849ad`.
- **Next exact-head M51 run:** run `53020322337`, job `164171652913`; focused M51 tests passed (11); full suite had one failure in `test_adapter_capability_descriptor_cannot_change_during_recovery`. The test constructed the restarted workflow with a new signing key, causing an existing append-only SIGNED_EVIDENCE_VERIFIED identity conflict before the intended capability-drift gate. The test now reuses the original signing key so the restart fixture isolates adapter descriptor drift.
- **Eventuality validation run:** run `53020322221`, job `164171652849`; all Python schema/catalog/reconciliation checks passed, but actionlint rejected `.github/workflows/researchos-vertical-workflow.yml` because a literal backslash-n was inserted into the paths list. Repaired to an actual YAML line break in commit `081609b931e0281e388e6ee69efe868f411677ae`.
- **Latest source head at this addendum:** `081609b931e0281e388e6ee69efe868f411677ae`; a fresh 24-check set was queued/in progress at inspection. The current set supersedes neither prior failures nor incomplete checks; no current-head result is promoted to PASS here.
- **Coverage correction:** RVO-008 and RVO-009 have executable test references, but their taxonomy-classification dimensions remain NOT_IMPLEMENTED. The other dimensions remain NOT_TESTED until exact-head evidence is reviewed. RVO-011/RVO-012 also remain UNCLASSIFIED; no local class is assigned to canonical E001–E160.
- **Disposition:** PR #1229 remains open and unmerged. Next action is to inspect all 24 checks on the latest head, including the dedicated vertical-workflow acceptance and actionlint/catalog workflow, and repair any demonstrated failures before considering merge. Independent reproduction and formal refinement proof remain NOT PERFORMED.
