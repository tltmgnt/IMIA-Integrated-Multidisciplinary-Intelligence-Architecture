# ALR-04 Eventuality Assurance Plan

**Scope:** signed portable checkpoints and read-only crash-recovery assessment.  
**Authority:** existing `ResearchEventStore` and `alr_assurance_contract`; no competing event store or reproduction registry is introduced.

## 1. State-transition model

The checkpoint lifecycle is intentionally narrower than the repository-wide research lifecycle:

`UNCREATED → CREATED → DIGESTED → SIGNED → RETAINED_EXTERNALLY → PRESENTED_FOR_VERIFICATION → VERIFIED`

Recovery assessment then produces one of:

- `MATCH`
- `LOCAL_AHEAD_OF_ANCHOR`
- `LOCAL_BEHIND_ANCHOR`
- `DIVERGED_AT_OR_BEFORE_ANCHOR`
- `INVALID_CHECKPOINT` (raised as `ALRRecoveryError`)
- `RECOVERY_REQUIRED` (assessment cannot safely complete)

Only `MATCH` is a clean comparison. Every other comparison is quarantined or rejected. The code does not transition scientific claims, authorize restores, or repair the store.

## 2. Event matrix

The canonical records, including trigger, response, evidence, failure handling, recovery, terminal disposition, test reference and governance, are in `ALR_04_EVENTUALITY_CATALOG.json`.

| Event IDs | Event class | Required behavior | Executable evidence |
|---|---|---|---|
| ALR04-001–002 | Malformed input and schema | Reject missing, extra or unsupported fields | malformed checkpoint tests |
| ALR04-003–004 | Key identity and signature | Require Ed25519 key type and reject invalid encoding/signature | wrong-key and malformed-signature tests |
| ALR04-005 | Digest integrity | Verify canonical checkpoint digest and anchored prefix digest | tamper and divergence tests |
| ALR04-006 | SQLite integrity | Fail closed on store verification errors | inherited store tests; ALR fault injection pending |
| ALR04-007 | Exact match | Return MATCH without mutation | empty/non-empty round-trip tests |
| ALR04-008 | Exact append-only continuation | Confirm anchored digest at the exact anchored sequence | local-ahead exact-prefix test |
| ALR04-009 | Divergence | Quarantine equal-length or longer divergent history | equal-length and divergent-prefix tests |
| ALR04-010 | Missing history | Quarantine local-behind state | local-behind test |
| ALR04-011 | Concurrent mutation | Fail closed if verified snapshot and prefix read disagree | injection test pending |
| ALR04-012 | Dependency/environment | Never report MATCH after unexpected crypto or SQLite failure | injection test pending |
| ALR04-013 | Retention/rollback | Do not claim anti-rollback without independently controlled retention | external archive out of scope |
| ALR04-014 | Restore | Never automatically rewrite or reconstruct history | governed restore out of scope |
| ALR04-015 | Evidence lineage | Revalidate when relevant source, tool, key or dependency changes | exact-head CI and key-policy integration pending |

Catalog status is deliberately not promoted to PASS until test execution and evidence are recorded. A catalog entry is not executable coverage by itself.

## 3. Event coverage requirements

Report each dimension separately:

- Detection: the trigger is rejected or classified by executable behavior.
- Classification: the correct disposition is returned, not merely an exception.
- Handling: fail-closed/quarantine behavior is asserted.
- Evidence: checkpoint, digest, exact commit and result can be inspected.
- Recovery: safe retry or governed manual path is defined and tested.
- Governance: no unauthorized repair, evidence promotion or claim promotion occurs.

For a dimension, use `PASS` only when its test is executed successfully at the exact head. Otherwise use `NOT_TESTED`, `FAIL`, `BLOCKED`, `NOT_IMPLEMENTED`, or justified `NOT_APPLICABLE`. Do not calculate aggregate coverage from documentation-only entries. For the multiplicative score, an untested required dimension makes the score unverified rather than implicitly 100%.

## 4. Failure-injection plan

| Injection | Expected result | Current test status |
|---|---|---|
| Missing/extra fields, wrong schema | Reject checkpoint | malformed-field/schema tests authored |
| Boolean/negative count | Reject checkpoint | authored |
| Wrong commit shape or digest | Reject checkpoint | authored |
| Invalid base64 or wrong signature length | Reject checkpoint | authored |
| Wrong public key | Reject checkpoint | authored |
| SQLite corruption / quick-check failure | Fail closed; preserve database | pending |
| Divergent event at anchored sequence with longer local tail | DIVERGED_AT_OR_BEFORE_ANCHOR | authored |
| Equal-length divergent event history | DIVERGED_AT_OR_BEFORE_ANCHOR | authored |
| Valid exact prefix plus local tail | LOCAL_AHEAD_OF_ANCHOR | authored |
| Truncated local history | LOCAL_BEHIND_ANCHOR | authored |
| Append during verification/read interval | RECOVERY_REQUIRED error | pending deterministic injection |
| Missing anchor key / external receipt | Reject or BLOCKED; no trust inference | caller integration pending |
| Crash during checkpoint persistence | no partial trusted receipt; external persistence not implemented | out of scope |

## 5. Recovery and replay plan

1. Preserve the original checkpoint bytes and its external provenance.
2. Verify schema, canonical digest and signature against a separately governed public-key binding.
3. Verify the local event store; do not reconstruct it during assessment.
4. Compare the anchored digest against the local event at the checkpointed sequence.
5. On mismatch, preserve both checkpoint and local store, mark the result quarantined, and capture diagnostic digests.
6. Do not replay, truncate, rewrite or merge event histories automatically.
7. Restore only through a separately approved backup procedure with source verification and a new linked recovery record.
8. Re-run the exact-head tests and independent reproduction after any repair.

The current implementation performs steps 2–5. External retention, a protected monotonic high-water mark, durable quarantine records, and trusted restore remain separate work.

## 6. Acceptance tests

Required gates before acceptance:

- [ ] Focused recovery tests pass at the exact PR head.
- [ ] Catalog validates against its JSON Schema.
- [ ] Full relevant ALR regression suite passes.
- [ ] Fault-injection tests cover SQLite failure and concurrent mutation.
- [ ] Workflow logs and head SHA are inspected.
- [ ] Clean-checkout independent reproduction is recorded.
- [ ] Anchor ID is bound to a governed public key.
- [ ] Retention/rollback limitations remain explicit.
- [ ] No test or catalog status is promoted without its evidence.

## 7. Residual risks

- The current API receives a public key from its caller; it does not authenticate the anchor operator or enforce an anchor-ID/key registry.
- A signed checkpoint is useful only if it is independently retained and retrievable.
- There is no protected monotonic high-water mark or anti-rollback guarantee.
- The read-only comparison is not an automatic restore system.
- No formal theorem or scientific validity claim is established by these checks.
