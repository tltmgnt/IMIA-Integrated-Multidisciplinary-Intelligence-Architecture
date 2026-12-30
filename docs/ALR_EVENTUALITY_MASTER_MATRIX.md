# IMIA-ALR Rust Verifier — Eventuality Matrix

## Scope and UEE alignment

This is a bounded, evolving inventory for the Rust verifier and its Python-produced synthetic evidence bundle. It is not an exhaustive future-failure list and it does not define the canonical E001–E160 taxonomy. The event IDs `ALR-EVT-###` are local component identifiers only; they are not UEE canonical IDs.

The structure adopts the Universal Eventuality Engineering (UEE) six-dimension assessment model: detection, classification, handling, persistence, governance, and verification. Each event has six independent dimension assessments. `mapped` means a control mapping exists; it does not mean the control has passed. No dimension is marked `verified` until a passing artifact is attached and bound to an exact 40-character source commit and SHA-256 evidence digest.

The UEE reference implementation's semantics are reused; IMIA does not create a competing assurance registry or claim authority over canonical taxonomy definitions. Canonical taxonomy adoption requires controlled review and versioning by the taxonomy owner.

## State and disposition

The verifier's bounded software operation is `INPUT_RECEIVED → PARSED → VALIDATING → ACCEPTED` or `REJECTED`. Infrastructure interruption, timeout, and resource exhaustion are not durable states in this component yet. An accepted verifier result is not a scientific-claim promotion.

## Event inventory

| ID | Event | Severity | Current status | Required disposition |
|---|---|---:|---|---|
| ALR-EVT-001 | Malformed JSON/root | Critical | NOT_TESTED | Reject without verdict promotion |
| ALR-EVT-002 | Unsupported schema | Critical | NOT_TESTED | Reject |
| ALR-EVT-003 | Digest mismatch/substitution | Critical | NOT_TESTED | Reject and retain original |
| ALR-EVT-004 | Physical/non-synthetic mode | Critical | NOT_TESTED | Reject physical evidence |
| ALR-EVT-005 | Claim promotion | Critical | NOT_TESTED | Reject promotion |
| ALR-EVT-006 | Missing/undeclared sample | High | NOT_TESTED | Reject; regenerate immutable bundle |
| ALR-EVT-007 | Replay mismatch | Critical | NOT_TESTED | Reject; replay required |
| ALR-EVT-008 | Ledger chain/transition fault | Critical | NOT_TESTED | Reject; preserve upstream history |
| ALR-EVT-009 | Malformed values/non-finite input | High | NOT_TESTED | Fail closed |
| ALR-EVT-010 | Cross-language digest disagreement | Critical | NOT_TESTED | Quarantine both results and minimize |
| ALR-EVT-011 | Timeout/cancel/resource limit | High | NOT_TESTED | Safe termination; no valid verdict |
| ALR-EVT-012 | Concurrent duplicate/partial write | Medium | NOT_TESTED | Isolate output; conflict detection |
| ALR-EVT-013 | Dependency drift/stale CI | High | NOT_TESTED | Revalidate exact commit/toolchain |
| ALR-EVT-014 | Restart/recovery/archive/supersession | Medium | NOT_IMPLEMENTED | Preserve original and link successor |
| ALR-EVT-015 | Unknown event | High | NOT_IMPLEMENTED | Record UNCLASSIFIED and block promotion |

The executable catalog and JSON Schema are `schemas/alr_eventuality_catalog.json` and `schemas/alr_eventuality_catalog.schema.json`. The structural test verifies unique local IDs, six unique UEE dimensions per event, legal UEE status values, and the evidence precondition for any future `verified` dimension.

## Current CI findings and repair hypotheses

The exact-head PR workflows exposed two independently actionable failures:

1. `M51 equivalence checks` failed because catalog events were encoded as positional arrays while the JSON Schema required objects. The smallest repair is to normalize every event to a named object and keep the schema strict.
2. `IMIA-ALR focused tests` and `IMIA three-language assurance` failed at `cargo fmt --check` because the verifier CLI source was not formatted. The module-level formatting skip did not cover the binary. The CLI has now been rewritten in rustfmt-compatible layout.

The broad M51 test log showed 2,627 passed, 42 skipped, 2 warnings, 35 subtests passed, and one catalog validation failure. This is a failure, not an overall pass.

## Coverage semantics

The catalog keeps implementation counts separate from tested counts. At this revision, tested counts are zero because the exact-head catalog, Rust formatting, and ALR integration checks have not passed. Dimension assessments remain `mapped`, `partially_mapped`, or `not_assessed`; none is `verified`.

## Recovery and replay rules

1. Never edit an accepted or rejected bundle in place.
2. Preserve original bytes, content digest, exact source commit, and verifier output.
3. A corrected bundle is a new artifact with a new digest and explicit supersession linkage.
4. A digest disagreement quarantines the disputed artifact; preserve both digests and the minimized counterexample.
5. An interrupted verifier run is incomplete—not accepted or rejected—and must be retried against retained input.
6. Software verification never authorizes scientific-claim promotion or physical actuation.

## Curriculum / continuity entry

PR #1116: exact head before these corrections was `2d3a1f8d72f2f68dad99b46afd1f97387d7423c3`. Observed failures: (a) catalog arrays violated the object schema; (b) `verify-alr-evidence.rs` formatting violated rustfmt. Repairs: normalized event records to named objects, added six UEE dimension assessments per event, enforced UEE status/evidence invariants in the catalog test, and formatted the CLI source. The new commit has not yet been verified by exact-head CI. No successful status is claimed.

## Next required transformations

1. Verify catalog schema and test on exact head.
2. Verify Rust formatting, unit tests, Clippy, and Python-to-Rust interoperability.
3. Add Unicode/non-BMP/number canonicalization golden vectors.
4. Implement durable structured rejection records and unknown-event persistence without duplicating CampaignEvidenceRegistry.
5. Add timeout/resource, restart, and recovery fault injection.
6. Link every verified UEE dimension to passing exact-commit evidence; do not promote mapped assessments automatically.


## Durable occurrence bridge (implementation status)

The Rust assurance crate already owns the append-only EventJournal; ALR does not create a second event store. The new assurance::alr_eventuality adapter converts ALR-local occurrence records into the existing EventRecord contract and appends them through that journal. Because ALR-EVT-### identifiers are not reviewed canonical E001–E160 mappings, the adapter persists them as event_id=UNCLASSIFIED and retains the local ID in the event type and evidence references. This prevents an unreviewed local label from acquiring canonical authority or being promoted to verified/reproduced/governed/accepted states.

The shared journal provides append-only API semantics, contiguous lifecycle checks, duplicate-ID rejection, a create-new writer lock, durable flush, and fail-closed read behavior for malformed/truncated records. It is not a cryptographic hash chain or tamper-proof archive. The separate Python ResearchEventStore remains the durable research-session event store; CampaignEvidenceRegistry remains the independent-reproduction authority; TECT-X remains the governance authority.

Adapter tests cover local-ID preservation, unclassified promotion rejection, and append/read through the existing journal. These tests are implementation evidence only until the exact-head assurance workflow passes. No ALR event dimension or event-level status is promoted by the existence of this adapter. Runtime invocation from the ALR verifier CLI, crash/restart fault injection, and linked recovery/supersession drills remain pending.


## Cross-language regression discovered after the Clippy repair

At exact commit `955499244e1235bba759b3b8d38e04aeb67363e9`, the ALR workflow passed the Python ALR regression suite, Rust formatting, the independent Rust verifier test/build step, Clippy, and catalog validation. The Python-to-Rust interoperability test then failed because Rust recomputed a different bundle content digest. This is a semantic serialization/interoperability failure, not a lint or catalog failure.

The bundle contains volatile monitoring-age diagnostics calculated from two adjacent wall-clock timestamps. A sub-millisecond floating-point age can be rendered differently by Python and Rust JSON serializers. The current repair rounds only the reported diagnostic age to millisecond precision; the unrounded value is still used for freshness/stop decisions. A regression test pins the report representation. This is a bounded repair hypothesis pending exact-head CI, not yet a verified root cause or accepted fix.

The shared-journal adapter and its focused test were added after the failing run, and the ALR workflow was updated to execute those tests and register itself in the central curriculum evidence intake. The next exact-head run must establish both cross-language digest agreement and shared-journal adapter tests. Workflow runs with failure conclusions but zero jobs/logs remain UNCLASSIFIED; no step-level cause is inferred.


## ALR-07 — structured rejection persistence (implementation added)

The ALR adapter now accepts a structured verifier rejection containing an
occurrence ID, local event identifier, rejection code, input digest, diagnostic
digest, source component, timestamp, and optional exact commit. It appends
through the existing EventJournal as a two-record `CREATED → INVALID`
lifecycle. The failure record is `UNCLASSIFIED`, `FAILED`, and governance
pending. Unknown local IDs are preserved in the event type while normalized
to local catch-all `ALR-EVT-015`; no canonical E001-E160 mapping is invented.

Tests cover ordinary digest mismatch persistence, unknown-ID retention, and
rejection of malformed digests before writes. The appends are not atomic as a
pair; an interruption can leave a CREATED-only occurrence that must be
preserved and recovered through a linked follow-up. The helper is not yet
invoked by the verifier CLI. Runtime integration and interruption fault
injection remain pending.

**Status at this PR:** IMPLEMENTED; EXACT-HEAD VERIFICATION PENDING.
The workflow's existing ALR journal test command is the intended executable
oracle. No event dimension is marked verified until that exact-head run passes.
