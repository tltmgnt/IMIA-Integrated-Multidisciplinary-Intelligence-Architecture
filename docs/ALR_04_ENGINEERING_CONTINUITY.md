# ALR-04 engineering continuity

- **PR:** #1127 — ALR-04 crash recovery and external audit anchoring.
- **Branch:** `feat/alr-04-crash-recovery-anchor`.
- **Original code head:** `07135acdcb2ace7521e25e2b51a9aaf404006c37`.
- **Repair commits:** `6bba8475d8cf1b599ce208306db702fde3fade70` (implementation) and `8c734033b2a4403d958a1a1c610f62c24a3adaef` (regression tests).
- **Objective:** signed checkpoints over ResearchEventStore session heads and read-only crash-recovery comparison.

## Observed defect

The original assessor classified any longer locally valid event chain as `LOCAL_AHEAD_OF_ANCHOR` without verifying that the checkpointed chain was an exact prefix. A divergent chain with more events could therefore receive an inaccurate disposition.

## Repair

- Verify checkpoint schema, field types, commit SHA shape, SQLite quick-check result, canonical digest, base64 encoding, Ed25519 signature length and signature validity.
- Compare the exact event digest at the anchored sequence, not only event counts and final local head.
- Return `DIVERGED_AT_OR_BEFORE_ANCHOR` when the local history does not contain the anchored prefix.
- Fail closed if the local store changes between integrity verification and prefix inspection.
- Preserve read-only behavior; no automatic repair or historical mutation is introduced.

## Tests authored

- Empty and non-empty checkpoint round trips.
- Checkpoint tampering and wrong public key.
- Malformed event count, digest, commit, SQLite result and signature fields.
- Valid local-ahead continuation.
- Divergent local-ahead prefix.
- Equal-length divergence.
- Local-behind checkpoint.

## Failed hypotheses / lessons

- **Rejected:** event-count comparison is sufficient to distinguish local-ahead from divergence.
- **Reason:** a valid local chain can have a different event at or before the anchored sequence.
- **Reusable rule:** a checkpoint comparison must validate the checkpointed prefix identity before classifying any longer local history as an append-only continuation.

## Verification and disposition

- **Implemented:** yes, at repair commits listed above.
- **Tests authored:** yes.
- **Test execution:** pending exact-head workflow evidence; no local execution is claimed.
- **Exact-head CI:** pending; no workflow run was returned for head `8c734033b2a4403d958a1a1c610f62c24a3adaef` at inspection time.
- **Independent reproduction:** not performed.
- **Formal proof:** not supplied.
- **Known limitations:** no external archive integration, no protected high-water mark, no trusted key-identity registry, no automatic repair, and no trusted restore procedure.
- **Disposition:** IMPLEMENTED; VERIFICATION PENDING; keep PR draft.

