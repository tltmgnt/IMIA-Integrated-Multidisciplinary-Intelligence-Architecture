# UEEE Evidence and Reproducibility Contract Matrix (E081–E096)

## Status and authority

This document decomposes the canonical E081–E096 definitions in
`research/p-vs-np/eventuality/EVENTUALITY_CATALOG.json` into event-specific
observable contracts and test obligations. The catalog remains authoritative
for event identity, trigger, response, and disposition.

**Implementation status: SPECIFICATION ONLY.** The universal registry currently
marks E081–E096 UNMAPPED, with no handler, guard, test reference, recovery
reference, tested commit, or TECT-X decision. This matrix does not change those
fields and does not claim runtime coverage.

## Shared contract

Every observation must be bound to an identified experiment/artifact/claim or
commit context, an exact source commit, a source component, event time, and
content-addressed evidence references. If context is absent, preserve an orphan
occurrence and block dependent promotion.

The classifier/handler boundary must:
- distinguish NOT_OBSERVED from an observed negative result;
- preserve original bytes, references, and raw diagnostics before recovery;
- verify byte digests separately from origin authenticity;
- never infer chronology from wall-clock timestamps alone;
- preserve independent operator, implementation, and environment identities;
- keep execution/replay receipts non-promoting until TECT-X governance;
- append linked secondary failure/recovery events rather than overwrite history;
- return fail-closed INCOMPLETE, REJECT, REVIEW, DISCREPANCY, LIMITED,
  FURTHER_TESTING, or SUPERSEDED outcomes as specified below.

## Event-to-contract-to-test matrix

| ID | Canonical trigger | Required contract / observable predicate | Expected disposition | Focused test obligation |
|---|---|---|---|---|
| E081 | All artifacts present | Require the complete declared artifact set; recompute each digest from retrieved bytes and compare to its manifest digest. Presence alone is insufficient. | CONTINUE only when every required artifact is present and digest-valid; otherwise emit the corresponding missing/mismatch event. | `test_e081_requires_complete_set_and_verifies_each_digest`; cover empty set, missing member, valid bytes, and one mismatched digest. |
| E082 | Artifact missing | Compare the declared required-artifact manifest with the actually retrievable artifact set; retain the missing artifact identity and retrieval result. | INCOMPLETE | `test_e082_records_missing_artifact_without_fabricating_digest`; missing one of many, all missing, and optional-vs-required distinction. |
| E083 | Artifact digest mismatch | Hash exact retrieved bytes using the declared algorithm and compare with the expected content address; never rewrite the expected digest to match. | REJECT | `test_e083_rejects_digest_mismatch_and_preserves_both_values`; altered byte, malformed digest, and algorithm mismatch. |
| E084 | Artifact URI inaccessible | Attempt retrieval under a bounded policy; retain the exact URI/reference, attempt metadata, and transport/status diagnostic without treating inaccessible as absent-at-origin. | INCOMPLETE | `test_e084_preserves_reference_and_retrieval_failure`; timeout, not-found, permission-denied, unsupported scheme, and retry exhaustion. |
| E085 | Artifact origin untrusted | Evaluate origin/authenticity policy independently of byte integrity; a valid digest proves byte identity only, not who supplied it. | REVIEW | `test_e085_digest_validity_does_not_imply_trusted_origin`; trusted signer, unknown signer, invalid signature, and absent trust policy. |
| E086 | Timestamp inconsistent | Validate timestamp syntax, timezone/offset, monotonic sequence constraints, and signed/source chronology where available; retain conflicting observations. | REVIEW | `test_e086_flags_chronology_conflict_without_rewriting_time`; out-of-order events, impossible interval, timezone ambiguity, and clock skew. |
| E087 | Machine metadata missing | Compare required environment fields with captured metadata; distinguish missing, redacted, and not-applicable fields. | REVIEW | `test_e087_reports_missing_environment_fields`; absent OS/architecture/runtime/toolchain and explicit not-applicable. |
| E088 | Dependency lock missing | Check the experiment's declared dependency-lock requirement and retained lock artifact; do not substitute a current resolver snapshot for the original lock. | REVIEW | `test_e088_marks_missing_lock_as_reproducibility_limit`; required lock absent, lock present and hashed, and lock not required by declared profile. |
| E089 | Random seed missing | For stochastic execution, compare declared determinism policy with captured seed/RNG state; do not invent or backfill a seed after execution. | REVIEW | `test_e089_detects_missing_seed_only_when_stochastic`; stochastic missing/present seed and deterministic profile. |
| E090 | Primary and replay outputs match | Compare canonicalized outputs under a declared comparison policy, while retaining raw output digests and the policy/version used. Matching output is replay evidence, not independent implementation or claim acceptance. | REPRODUCED | `test_e090_requires_exact_inputs_and_declared_output_comparison`; exact match, normalization policy, and changed input must not count as reproduction. |
| E091 | Primary and replay outputs differ | Preserve both raw outputs and their identities; produce a structured diff and quarantine any dependent promotion pending investigation. | DISCREPANCY | `test_e091_retains_both_outputs_and_blocks_promotion`; byte mismatch, semantic mismatch under comparator, and missing side. |
| E092 | Same operator performs both runs | Compare authenticated operator identities across primary and replay records; do not label the result fully independent when identities match or are unavailable. | LIMITED | `test_e092_same_or_unknown_operator_is_not_independent`; same identity, distinct identity, missing identity. |
| E093 | Same implementation performs both runs | Compare implementation identity/version/digest, not display names; same implementation cannot establish independent-implementation reproduction. | LIMITED | `test_e093_implementation_identity_controls_independence`; same digest with different label, distinct digest, and missing digest. |
| E094 | Same environment performs both runs | Compare declared environment fingerprints and componentized environment metadata; same environment is a limitation, not proof that replay is invalid. | LIMITED | `test_e094_same_environment_is_reported_as_limited`; same fingerprint, distinct fingerprint, and incomplete fingerprint. |
| E095 | Replay cannot complete | Preserve replay attempt, partial outputs, failure classification, resource/timeout diagnostics, and linked attempt identity; never emit REPRODUCED. | FURTHER_TESTING | `test_e095_incomplete_replay_preserves_partial_evidence`; timeout, crash, cancelled, missing artifact, and retry linkage. |
| E096 | Evidence is superseded | Require a superseding evidence identity and explicit lineage relation; retain the superseded record and reason, and invalidate only dependent claims/decisions within the declared scope. | SUPERSEDED | `test_e096_supersession_is_append_only_and_scoped`; valid successor, missing successor, cycles, unrelated claim, and historical lookup. |

## Cross-event invariants and acceptance tests

1. **No false promotion:** E081/E090 may produce candidate evidence only. They do
   not set registry coverage to PASS, mark a mapping VERIFIED, or authorize a
   claim. TECT-X remains the governance authority.
2. **No conflation:** E082 (missing), E083 (digest mismatch), E084 (inaccessible),
   and E085 (untrusted origin) remain distinct classifications.
3. **Identity separation:** E092, E093, and E094 assess operator,
   implementation, and environment independence separately. A distinct value
   in one dimension cannot compensate for sameness or absence in another.
4. **Append-only lineage:** E091, E095, and E096 retain primary, replay,
   discrepancy, failure, and supersession records with explicit links.
5. **Fail-closed dependencies:** missing context, malformed evidence, failed
   persistence, unknown comparison policy, or absent authorization blocks
   dependent promotion and emits a secondary failure occurrence where possible.
6. **Exact-commit evidence:** every eventual implementation test must be bound
   to the exact tested commit; a later source change invalidates that test as
   final-head evidence.

Required contract-suite coverage after implementation:
- one positive, one negative, and one boundary case for every event;
- fault injection for retrieval, hashing, clock, metadata, persistence, and replay;
- idempotent retry and non-idempotent linked-attempt tests;
- append-only history and supersession-cycle rejection;
- integration tests against the owning evidence/reproduction stores;
- independent clean-checkout replay before any independent-reproduction claim.

## TGA-Ω assessment obligations

Do not fill registry TGA dimensions from this document alone. The implementation
review must separately assess structural, functional, temporal, dependency,
constraint, causal, evidence, recovery, governance, and learning gaps for each
event. Causal labels must distinguish observed, inferred, and unknown.

## Implementation sequence

1. Identify and inspect the authoritative artifact/evidence and reproduction
   store APIs; do not create a parallel evidence registry.
2. Implement E081–E089 artifact intake and provenance/metadata checks against
   those APIs.
3. Implement E090–E095 replay comparison and independence assessments.
4. Implement E096 append-only supersession lineage and scoped invalidation.
5. Add event-specific positive, negative, boundary, concurrency, and failure
   injection tests.
6. Update registry handler/test/coverage references only after exact-head tests
   pass and review establishes the mapping.
7. Request TECT-X review; do not self-accept.

## Explicit non-claims

This matrix is not an implementation, execution record, independent
reproduction, authenticity guarantee, formal proof, or mathematical result.
Until event-specific handlers and evidence are implemented and verified,
E081–E096 remain UNMAPPED / NOT_IMPLEMENTED.
