# ALR-06 engineering continuity

- **Work item:** PR #1129 — ALR-06 independent laboratory reproduction assessor.
- **Branch:** `feat/alr-06-independent-reproduction`.
- **Original code head:** `4ac700ca5243ec981dd346981dd7e00f942a5401`.
- **Repair starting head:** `9cdc08a695d907a4609ab99401beb3d620385045`.
- **Objective:** compare two run manifests bound to identical input, source, command, and toolchain identities without overstating what manifest comparison proves.

## Observed baseline failure

Focused ALR run `52647440893`, job `162924137566`, checked out exact head `9cdc08a695d907a4609ab99401beb3d620385045`. Package installation and module compilation passed. Test collection failed before any ALR test executed because `cryptography` was absent while importing `tests/test_alr_signed_evidence_audit.py` and `tests/test_alr_trusted_key_policy.py`. The workflow installed `.[dev]`, while those existing tests require the `annotation-test` extra. Rust/interoperability steps were skipped. Generic CI and curriculum intake runs returned no jobs in the available API response; their causes remain UNKNOWN / UNCLASSIFIED.

## Design flaw found and corrected

The original assessor returned `REPRODUCED` when two untrusted manifests merely declared the same output digest. It did not retrieve/rehash raw artifacts, authenticate operator identities, attest environment isolation, or require distinct implementation IDs. It also failed to require command/toolchain identity agreement. Those omissions made the status stronger than its evidence.

The repaired contract:
- returns `RECORDED_UNVERIFIED` for matching declared output digests;
- retains `NOT_REPRODUCED` for declared output-digest disagreement;
- requires distinct run, operator, implementation, and environment identifiers;
- binds both runs to the exact required input digest and full lowercase source commit SHA;
- requires matching command and toolchain digests;
- explicitly records that artifact retrieval, identity authentication, environment attestation, registry validation, and scientific truth are not established;
- sets claim transition to NONE, evidence promotion to NOT_AUTHORIZED, and TECT-X governance to REVIEW_REQUIRED.

## Files changed

- `src/imia/alr_independent_reproduction.py`: fail-closed manifest validation and bounded unverified outcome.
- `tests/test_alr_independent_reproduction.py`: malformed, boundary, identity, method, digest, deterministic, negative, and no-promotion tests.
- `.github/workflows/alr-tests.yml`: installs `annotation-test`, compiles/tests ALR-06, and adds the feature base branch to PR triggers.
- `schemas/alr_06_eventuality_catalog.json` and `.schema.json`: 17 scoped eventualities and validation contract.
- `tests/test_alr_06_eventuality_catalog.py`: schema/uniqueness/status validation.
- `docs/ALR_06_EVENTUALITY_MATRIX.md`: event matrix, coverage, failure injection, recovery, and TGA gaps.

## Authority boundaries and remaining gaps

`CampaignEvidenceRegistry` remains the authoritative campaign/reproduction validator; `ResearchEventStore` remains the durable research event authority; TECT-X governs claim-state transitions. ALR-06 does not yet connect to any of them. Raw artifact retrieval and rehash, identity authentication, environment attestation, durable event persistence, idempotency, crash/restart recovery, and unknown-event intake remain NOT_IMPLEMENTED.

## Verification

Repair commits have been authored, but exact-head CI for the repaired source and expanded tests has not yet been observed. The 17 eventuality catalog entries remain NOT_TESTED or NOT_IMPLEMENTED; no PASS is claimed. Independent clean-checkout reproduction NOT PERFORMED. Formal proof NOT APPLICABLE to this bounded comparator and NOT PERFORMED.

**Disposition:** IMPLEMENTED; exact-head verification PENDING; PR must remain open and unmerged.


## Follow-up branch reconciliation

- **Current head:** `e4818b5e17027cdcb1f69c0b50b47eb48d43a496`.
- **Base head incorporated:** `1dc6a239c2fc44410603f0a0880ac8528e18875d`.
- **Merge commit:** `e4818b5e17027cdcb1f69c0b50b47eb48d43a496`; parents are the prior repair head `a4da875bf72017b7066bc3b405a7ea968bce9bf4` and the base commit above.
- The base branch had advanced by one workflow-only commit. Its workflow additions referenced `alr_recovery_anchor` and `alr_tect_governance` source/test files that were absent from both the PR head and base branch at inspection. The merge tree deliberately retained the PR's corrected workflow rather than adding nonexistent paths. The base commit is now an ancestor; compare reports 19 commits ahead, 0 behind.
- **Exact-head Actions:** no workflow runs or commit status records were returned for the merge head. This is NOT_TESTED, not PASS. PR remains draft. No local test execution is claimed.


## Latest authored state

- **Latest branch head after this continuity update:** `9e819d79fec47bcd98f9bdbd051ce2ce0813311f`.
- **Exact-head workflow runs:** none returned for `push` or `pull_request`; combined commit status contains no checks. This is NOT_TESTED.
- **PR state:** open and draft; compare against base is ahead 20 / behind 0. GitHub mergeability is still being recalculated (null/unknown); no merge was attempted.


## Merge-conflict repair and current-head reconciliation (2026-12-30)

- **Requested repair:** resolve the merge conflict referenced by PR comment 8207688210.
- **Conflict location:** `.github/workflows/alr-tests.yml`.
- **Conflict-resolution commit observed:** `d5c2d6098f9db30c3c4cc4bbec2a1db887b1cc83`, a two-parent merge commit whose parents are the prior ALR-06 head `6fcc8898536655e93963ee17a16faaf53d6ab1f8` and base snapshot `c6b8b87931ea6834560be75b0daad64bf913761b`. Its commit message explicitly records the workflow conflict. The merged workflow retains the ALR-06 module and catalog tests and installs the `annotation-test` extra.
- **Current PR snapshot:** head `57fdf9210f6bf673dfc45abc6aabca68f9711983`; base `feat/alr-assurance-contract` at `ba6e7c82f10f19f263a66149cb9b3b227305cb6e`; compare is 23 commits ahead / 0 behind; GitHub reports `mergeable=true`, PR remains OPEN and DRAFT.
- **Status correction:** the PR summary previously said matching declared outputs produce `REPRODUCED`. This contradicts the implementation. Correct status is `RECORDED_UNVERIFIED`; declared output mismatch is `NOT_REPRODUCED`. The PR description is being reconciled to the implementation's actual bounded semantics.
- **Exact-head Actions observation for `57fdf9210f6bf673dfc45abc6aabca68f9711983`:** pull-request focused ALR run `52665115677` concluded `action_required`; push focused ALR run `52665113332` concluded `action_required`. Job-list endpoints returned zero jobs for both. Related Lean, C++17, M51, polynomial-equivalence workflows also returned `action_required` with zero job records. Generic CI run `52665111434` and curriculum-evidence run `52665109777` concluded `failure`, but their job-list endpoints returned zero jobs. Causes are UNKNOWN / UNCLASSIFIED; do not infer test failures or passing results.
- **Assurance status:** authored test coverage is not execution evidence. Exact-head tests are NOT_TESTED; independent clean-checkout reproduction NOT_PERFORMED; artifact retrieval/rehash, identity authentication, environment attestation, CampaignEvidenceRegistry/ResearchEventStore/TECT-X integration, durable persistence/recovery, and unknown-event intake remain NOT_IMPLEMENTED in this module.
- **Disposition:** merge conflict resolved and branch/base ancestry reconciled; PR remains open/draft; no merge or verification promotion authorized.

### Universal Eventuality Engineering alignment

Use the six assurance dimensions—Detection, Classification, Handling, Evidence, Recovery, and Governance—as the assessment axes for each ALR-06 eventuality. The present scoped catalog has 17 eventualities, yielding 102 event-dimension obligations (17 × 6), not the broader 960-obligation UEE target (160 × 6). Do not invent the missing E001–E160 taxonomy or claim exhaustive coverage. Keep the canonical 160-event taxonomy under controlled definition, review, and versioning in the Universal-Eventuality-Engineering project; map ALR-specific events only after stable canonical identifiers and version compatibility are established.
