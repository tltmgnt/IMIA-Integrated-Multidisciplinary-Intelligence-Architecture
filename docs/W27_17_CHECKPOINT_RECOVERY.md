# W27.17 — Witnessed checkpoint recovery and reconciliation

## Purpose

W27.15 provides a transactional local checkpoint pin. W27.16 binds accepted
checkpoint state to a signed compare-and-swap receipt in an independently
operated anchor domain. W27.17 adds a read-only recovery assessment that
reconstructs the anchored head from its complete receipt history and checks a
candidate signed Merkle tree head against that latest state.

## API

The assess_checkpoint_recovery function accepts the complete ordered anchor
receipt history beginning at sequence one, the pinned receipt-verification
public key and expected anchor domain, the candidate signed Merkle tree head
and its authority public key/log ID, and the currently observed local pin (or
None if it is missing).

The verifier checks every receipt signature, trust-domain binding, unique
request ID, contiguous sequence, and prior-to-next checkpoint digest link.
It then verifies the candidate tree-head signature and requires its W27.16
checkpoint-state digest to equal the latest anchored digest.

## Outcomes

- MATCHES_ANCHOR: local pin exactly matches the anchored candidate; action NO_ACTION.
- MISSING: candidate is supported by complete signed anchor history, but the
  local pin is absent; action REBUILD_LOCAL_PIN_AFTER_OPERATOR_REVIEW.
- CONFLICTS_WITH_ANCHOR: local state differs from the anchored candidate;
  action QUARANTINE_LOCAL_STATE_AND_REVIEW.
- Invalid, incomplete, replayed, tampered, or forked evidence fails closed
  with STOP_AND_INVESTIGATE.

This is an assessment only. It does not write the pin store, restore a
database, authenticate administrators, establish trusted time, or prove that
the anchor is operationally independent. An operator must review the
candidate and its out-of-band trust assumptions before performing restoration.

## Validation

Tests cover complete two-receipt history, missing local state, matching local
state, conflicting local state, receipt tampering, skipped genesis, unanchored
candidate substitution, wrong anchor domain, and receipt replay.

## Limits

The verifier trusts the supplied receipt-verification key and candidate
authority key as configured trust roots. Complete receipt history is required;
a suffix cannot independently establish genesis. Cryptographic validity does
not establish trusted time, key custody, service independence, event
completeness, local database integrity, or scientific truth.
