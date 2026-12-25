# W27.12 — Witnessed Merkle transparency log

## Purpose

W27.11 supplies signed, hash-linked registry checkpoints. W27.12 adds a portable
Merkle transparency-log representation so a verifier can check that a particular
canonical event is included in a published tree and compare signed tree heads
obtained from different observers.

## Interface

- Canonical JSON leaves are domain-separated with the RFC-6962 leaf prefix.
- Internal nodes use a distinct domain-separation prefix.
- Inclusion proofs are generated and verified for arbitrary tree sizes.
- Signed tree heads bind log ID, tree size, Merkle root, issue-time string,
  authority public key, and the preceding tree-head digest.
- Verifiers can pin the previous tree-head digest and a minimum accepted size.
- Split-view detection flags same-log, same-size heads with different roots.

## Security boundaries

This is a verification and evidence-format layer, not a hosted transparency
service. It does not publish or replicate data, authenticate observer identities,
provide trusted time, guarantee durable anti-rollback storage, or establish
independent gossip. A caller must pin the authority key and prior tree-head
digest through a separately protected channel. A valid inclusion proof proves
membership relative to the supplied signed root; it does not prove that the log
contains every event that should have been submitted.

The linked prior-head digest gives continuity only when the verifier retains
and checks its trusted prior head. This implementation does not claim a
cryptographic Merkle consistency proof between arbitrary tree sizes; it uses
signed head linkage and cross-observer split-view comparison instead.

## Validation

Tests cover inclusion proofs for power-of-two and non-power-of-two tree sizes,
leaf tampering, signature and authority failures, pinned-head continuity,
minimum-size rollback rejection, non-growing tree rejection, and split-view
detection.
