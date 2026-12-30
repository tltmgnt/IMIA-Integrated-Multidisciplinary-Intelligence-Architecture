# ALR-04 — Crash recovery and external audit anchoring

ALR-04 creates signed portable checkpoints over the existing ResearchEventStore session head. The checkpoint binds the session ID, event count, chain head, repository commit and anchor identifier. An Ed25519 key signs the canonical checkpoint.

## Recovery comparison

The assessor validates the exact checkpoint field set, supported schema, field types, Git commit identifier, SQLite quick-check marker, canonical digest, signature encoding and Ed25519 signature. It then verifies the local event store and compares the checkpoint's anchored head with the local event at the same sequence.

| Local condition | Disposition | Recovery action |
|---|---|---|
| Same count and same anchored head | `MATCH` | `NONE_REQUIRED` |
| Local chain extends exact anchored prefix | `LOCAL_AHEAD_OF_ANCHOR` | `QUARANTINE_READ_ONLY` |
| Local history shorter than checkpoint | `LOCAL_BEHIND_ANCHOR` | `QUARANTINE_READ_ONLY` |
| Local history differs at or before anchored sequence | `DIVERGED_AT_OR_BEFORE_ANCHOR` | `QUARANTINE_READ_ONLY` |
| Malformed or unauthenticated checkpoint | `ALRRecoveryError` | Reject; preserve source evidence |

The assessor never rewrites, truncates or reconstructs event history. A mismatch is diagnostic and quarantined; no automatic repair is attempted. A concurrent change detected between local integrity verification and prefix inspection fails closed.

## Boundaries and trust assumptions

- This code creates and verifies checkpoint receipts; it does not operate an external archive, prove retention, or provide an independently protected high-water mark.
- SQLite remains locally mutable. Detection depends on independently retaining and retrieving the signed checkpoint.
- The caller must bind `anchor_id` to the correct public key through a separately governed trust configuration. Signature verification alone does not authenticate the human or organization operating the anchor.
- Recovery is diagnostic, not automatic repair. Restore requires a separately governed backup procedure and independently verified source.
- A valid signature and chain digest establish integrity relative to the supplied key and checkpoint, not scientific truth.
- No production disaster-recovery certification is claimed.

## Eventuality inventory

The component-specific inventory is `docs/assurance/ALR_04_EVENTUALITY_CATALOG.json`, with its schema at `docs/assurance/ALR_04_EVENTUALITY_CATALOG.schema.json`. It covers malformed input, schema/version, key/signature, digest tampering, SQLite integrity, valid continuation, divergence, shorter local history, concurrent mutation, dependency failure, unavailable anchor material and recovery/retention boundaries. Catalog presence is not proof of executable coverage.

Run `python -m pytest tests/test_alr_recovery_anchor.py -q`. Exact-head CI and clean-checkout independent reproduction remain required before this work is considered verified.
