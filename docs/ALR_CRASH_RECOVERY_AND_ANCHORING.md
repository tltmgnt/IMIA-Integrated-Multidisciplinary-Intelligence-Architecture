# ALR-04 — Crash recovery and external audit anchoring

Adds signed portable checkpoints over the existing ResearchEventStore session head.
The checkpoint binds session ID, event count, chain head, repository commit and
anchor identifier. An Ed25519 anchor signs the canonical checkpoint.

The recovery assessor verifies the signature and compares the checkpoint with the
local store. It never rewrites, truncates or reconstructs event history. Mismatches
are quarantined read-only.

## Boundaries

- This code creates and verifies checkpoint receipts; it does not operate an
  external archive, prove retention, or provide an independently protected
  high-water mark.
- SQLite remains locally mutable. Detection depends on independently retaining
  and retrieving the signed checkpoint.
- Recovery is diagnostic, not automatic repair. Restore requires a separately
  governed backup procedure and independently verified source.
- No scientific truth or production disaster-recovery certification is claimed.

Run pytest tests/test_alr_recovery_anchor.py. Exact-head CI and clean-checkout
reproduction are required before this work is considered verified.
