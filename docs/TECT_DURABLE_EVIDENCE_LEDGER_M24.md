# TECT-X M2.4 — durable evidence ledger and revalidation revisions

**Status:** implementation increment; SQLite-backed prototype. It is not an authenticated provenance service or scientific acceptance authority.

## Scope

M2.4 adds `imia.durable_evidence_ledger.DurableEvidenceLedger` as a durable append-only event ledger for claim-scoped evidence. It is deliberately separate from the in-memory `NoveltyRegistry`: this increment supplies persistence and reconstruction primitives without silently changing the existing registry's public lifecycle API.

### Implemented controls

1. **Durable event persistence:** SQLite stores ordered events by stream, including event type, canonical JSON payload, prior-event hash, and event hash.
2. **Transactional writes:** `append_events` uses one `BEGIN IMMEDIATE` transaction. Invalid batches and stale expected-head checks leave no partial event records.
3. **Evidence snapshots:** `create_revision` records a caller-provided evidence snapshot and its SHA-256 digest in an immutable `REVISION_CREATED` event.
4. **Revision lineage:** a revision may reference only an already-recorded parent revision in the same stream; duplicate revision IDs are rejected.
5. **Atomic revision lineage:** duplicate revision IDs and parent existence are checked inside the same `BEGIN IMMEDIATE` transaction as the revision insert, preventing concurrent writers from creating duplicate IDs or orphaned parents.
6. **Audit reconstruction:** `reconstruct` verifies event sequence, hash links, stored head metadata, revision snapshot digests, and parent ordering before returning the event history and revision index.
7. **Anti-rollback checks:** callers may retain a head hash outside the database and pass it as `expected_head_hash` to append or verify. This detects restoration of an older but internally consistent database snapshot when the external checkpoint is trustworthy.

## Minimal use

```python
from imia.durable_evidence_ledger import DurableEvidenceLedger

ledger = DurableEvidenceLedger("evidence-ledger.sqlite")
revision = ledger.create_revision(
    stream_id="claim:N1",
    revision_id="r1",
    parent_revision_id=None,
    evidence_snapshot={"evidence_ids": ["prior-art-1", "test-run-9"]},
    actor="evidence-custodian",
    rationale="Freeze the evidence set for revalidation",
)
trusted_checkpoint = revision["event_hash"]  # retain outside this database
ledger.verify("claim:N1", expected_head_hash=trusted_checkpoint)
```

To create a subsequent revalidation revision, supply the previous revision ID as `parent_revision_id` and a new immutable evidence snapshot. The ledger records lineage; it does not decide whether the new evidence is sufficient.

## Integrity and threat model

- The event hash is SHA-256 over canonical JSON containing stream ID, sequence, event type, payload, and previous hash.
- The SQLite transaction makes each batch atomic and serializes writers through SQLite's immediate write lock. Revision-ID uniqueness and parent-lineage validation occur under that same lock as the revision insert.
- A stored hash chain detects payload edits, event deletion in the middle, sequence changes, and inconsistent head metadata.
- A hash chain stored only in the same database cannot detect replacement of the entire database with an older internally consistent copy. A separately retained expected head hash is required for that threat.
- The design does not provide digital signatures, trusted timestamps, key management, authenticated actor identity, WORM storage, external transparency anchoring, or protection against an attacker who can rewrite both the database and the external checkpoint.
- SQLite durability depends on the host filesystem, backup policy, and deployment configuration. This prototype does not claim disaster-recovery guarantees.

## Assurance boundary

Evidence snapshots and actor/rationale fields are caller supplied. Hashes establish byte-level consistency of recorded data, not truth, authorship, artifact availability, reviewer independence, scientific validity, novelty, or theorem correctness. Revalidation is a new revision record; it does not automatically restore invalidated evidence or promote a claim. No execution, external action, PR merge, or research acceptance is authorized by ledger events.

## Validation

```bash
pytest tests/test_durable_evidence_ledger.py tests/test_novelty_registry.py
ruff check src/imia/durable_evidence_ledger.py tests/test_durable_evidence_ledger.py
```
