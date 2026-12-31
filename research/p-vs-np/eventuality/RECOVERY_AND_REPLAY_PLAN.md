# Recovery, replay and audit-preservation plan

1. Capture before repair: retain stdout/stderr, exit status, timestamps, input digest and available artifacts.
2. Never overwrite: retries receive new attempt IDs linked to the originating event.
3. Idempotency: retry only safe operations with a stable idempotency key; otherwise create a new authorized attempt.
4. Quarantine contradictory, corrupted, untrusted or mismatched artifacts.
5. Revalidate when CNF bytes, normalization, solver/checker binary, schema, dependencies or relevant commit changes.
6. If recovery fails, emit a secondary event, preserve available state and block dependent transitions.

| Failure | Recovery | Replay |
|---|---|---|
| Input/digest mismatch | Preserve original; correct source as new version | Reparse and recompute identity |
| Solver crash/timeout/resource limit | Preserve partial output and reason | New attempt with declared seed/config policy |
| SAT witness rejection | Preserve counterexample clause | Re-run independent checker after correction |
| Missing/invalid UNSAT certificate | Keep result UNVERIFIED | Acquire supported certificate and verify exact formula |
| Rust/C++ disagreement | Quarantine and minimize | Replay both on minimized and original cases |
| Lean failure | Preserve obligation and diagnostics | Re-run exact toolchain after repair |
| Artifact corruption | Quarantine; restore only digest-verified copy | Recompute digest and provenance |
| Stale CI | Mark check stale | Run required checks on exact current head |
| Partial write/restart | Recover transaction or append recovery event | Replay from durable checkpoint |
| Schema migration | Preserve source version and migration log | Validate migrated record and compatibility |
| Security incident | Contain and revoke compromised trust | Rebuild from trusted revision; revalidate affected evidence |

Independent replay uses existing CampaignEvidenceRegistry. Record distinct operator, implementation and environment identifiers, source revision, input digest, configuration, seed, resource envelope, output digests and comparison. Disclose shared dependencies/infrastructure. Matching output supports only the bounded experiment.

Append original event, recovery attempt, replay result and governance decision. Corrections link by causal/supersession identifiers; no destructive rewrite. If storage is unavailable, fail closed for evidence promotion.


## Rust journal recovery boundary

The PR #983 Rust journal uses a create-new sidecar lock to serialize concurrent append attempts. A concurrent writer receives a fail-closed lock error; it must not retry by overwriting. If the process terminates while holding the lock, the leftover lock requires explicit operator investigation before a new append. A malformed or truncated journal blocks reads and appends. Preserve the original file, record the recovery incident separately, and recover into a new versioned journal only after review. This journal does not provide cryptographic tamper evidence; use the established ResearchEventStore and archival policy for their defined roles.


## Module 13 TECT lifecycle recovery

- The ResearchEventStore remains the authoritative ordered session log. Rebuild the Controller projection only from `read_events`, which verifies the stored hash chain.
- A session containing any TECT transition requires the current CampaignEvidenceRegistry snapshot and a verified/restored ApprovalRegistry. Missing authorities block replay.
- Restore ApprovalRegistry only through `ApprovalRegistry.from_recovery_snapshot` with host-supplied signing key and approver authorizer. The recovery loader checks HMACs, audit-chain order, issuance/terminal lifecycle agreement, and record signatures.
- Revalidate the claim statement digest, registry snapshot digest, evidence record digests, review-request linkage, and campaign reproduction before applying a governed transition during replay.
- A rejected attempt is a separate `TECT_X_TRANSITION_REJECTED` event. Replay preserves it in the event log but does not apply it to the claim projection.
- If an approval is consumed but the ResearchEventStore append fails, do not reuse the approval. Reconcile the ApprovalRegistry recovery snapshot with the session event history. A new approval requires explicit review.
- If the ResearchEventStore is corrupt or unavailable, fail closed; no safe rejection append is claimed. Preserve the original store and diagnostics for operator recovery.
- If the CampaignEvidenceRegistry digest changes, quarantine replay and reopen affected claims for reassessment. Do not rewrite old events or substitute a new evidence record under the same ID.

### Authorization intent recovery

A TECT authorization intent is appended before one-time approval consumption. On restart, an intent with an approval still in ISSUED state may be resumed only when the request envelope, registry snapshot, and signed ApprovalRegistry snapshot match exactly. If the approval is already CONSUMED, REVOKED, or EXPIRED without a committed TECT transition or explicit authorization-failure event, replay blocks and reports manual recovery required. Never infer that consumption alone committed a claim-state transition, and never reuse the approval. The final transition event retains the consumed approval record and signed historical ApprovalRegistry snapshot; replay verifies that historical snapshot with the host-held trust root.

### Recovery entry points

- `restore_approval_registry_from_session` verifies each retained ApprovalRegistry recovery snapshot with the host signing key and requires snapshot event histories to extend the previous snapshot's event history.
- `recover_pending_tect_transitions` resumes only durable authorization intents whose approval remains ISSUED and whose full request and historical snapshot match. It records the resulting final transition in the existing ResearchEventStore.
- If the approval is already terminal, recovery stops and requires manual review plus a new independent approval. It never reuses a consumed approval.


## GTP-01 component-specific eventuality overlay

GTP-01 adds a local overlay at `research/general-theorem/EVENTUALITY_CATALOG.json`
with schema `EVENTUALITY_CATALOG.schema.json`. It identifies 23 theorem-contract
event classes, including malformed inputs, identity collisions, digest failures,
dependency cycles, challenged assumptions, stale evidence, timeout/cancellation,
resource exhaustion, partial persistence, replay, migration, concurrency,
cross-language disagreement, stale CI, and an explicit unknown-event route.

These are component-local `event_scope_id` values. They are deliberately NOT
mapped to canonical E001–E160: each retains `canonical_event_id=UNCLASSIFIED`,
`classification_status=UNCLASSIFIED`, and `investigation_required=true` until
the canonical taxonomy authority reviews the mapping. This prevents local
catalog presence from inflating canonical event coverage.

The validator `scripts/validate_gtp_eventualities.py` checks the Draft 2020-12
schema, uniqueness, required operational fields, test-reference existence,
unknown-event handling, and the prohibition on PASS without implementation
reference and exact tested commit. CI invokes this validator and pytest covers
its negative cases.

All six coverage dimensions for all 23 local events remain NOT_TESTED. The
catalog validator tests inventory integrity; it does not prove that individual
runtime handlers, event persistence, recovery, or governance paths work.
The Rust `assurance::eventuality::EventJournal` remains the existing lifecycle
and append-only journal primitive. A direct GTP Python-to-Rust event-emission
adapter and exact-head fault-injection/replay tests remain open work.

## ResearchOS vertical action recovery

For the ResearchOS vertical workflow, preserve each ACTION_INTENT_RECORDED event and link ACTION_OUTCOME_UNKNOWN to the same attempt identity. On restart, validate the event-store hash chain and semantic attempt ledger before any callback or side effect. Revalidate host authorization, reuse the exact proposal/approval, and retain the deterministic idempotency key while assigning a new attempt number.

A caught adapter exception or malformed result is uncertain, not failure-free. Record its exception class and failure stage. A process interruption may leave only the intent record; do not synthesize a success or outcome. Duplicate/gapped attempt numbers, orphan outcomes, identity mismatch, or corrupt storage block recovery. If adapter idempotency cannot be guaranteed, require manual reconciliation rather than retrying an unsafe side effect. Never rewrite or truncate historical events.


Legacy ResearchOS action histories from before per-attempt numbering are accepted only when their original per-event atomic identities and stable idempotency key match the pre-upgrade contract. A single legacy intent/outcome pair is interpreted as attempt 1; a lone legacy intent is also attempt 1. No historical record is rewritten. Ambiguous or malformed legacy histories block recovery.
