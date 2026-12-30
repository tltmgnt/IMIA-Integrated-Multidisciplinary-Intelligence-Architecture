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
