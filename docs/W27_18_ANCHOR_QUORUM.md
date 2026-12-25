# W27.18 — Independent-key checkpoint anchor quorum

## Purpose

W27.17 verifies one complete signed anchor history. W27.18 evaluates multiple
such histories and requires a configurable threshold of distinct Ed25519
receipt-signing keys to corroborate the same exact W27.16 checkpoint state.

## API

`assess_checkpoint_anchor_quorum(...)` accepts witness entries containing a
stable witness ID, receipt-verification public key, and complete genesis-to-head
receipt history. Each history is independently checked by W27.17. A threshold
of valid histories is required.

Duplicate witness IDs and duplicate receipt-signing keys fail closed. Invalid
histories are excluded and reported. If valid histories attest different
checkpoint-state digests, the verifier rejects the entire quorum rather than
choosing a majority fork.

## Security interpretation

A successful result establishes agreement among the configured distinct
receipt-signing keys for the candidate checkpoint state. It does **not**
establish independent ownership, administration, infrastructure, geographic
separation, secure key custody, trusted time, or availability. Those properties
require separately collected and audited operational evidence. A key count is
not an independence proof.

## Validation

Tests cover a two-of-two quorum, insufficient valid histories, duplicate keys,
duplicate witness identities, and conflicting independently signed checkpoint
states.

## Limits

All witnesses are checked against the same configured log/authority domain and
candidate signed tree head. Complete receipt histories are required. The
module is read-only and does not contact witness services, repair local pins,
or establish scientific truth.
