# W27.13 — Merkle append-only consistency proofs

## Purpose

W27.12 provides inclusion proofs and signed tree heads. W27.13 adds a proof that
a newer tree is an append-only extension of an older tree, without requiring
the verifier to download either tree's complete leaf set.

## Contract

- Generate RFC-6962-style consistency audit paths for every non-empty old
  prefix size up to the new tree size.
- Verify old/new tree sizes, roots, and proof nodes using the same domain-
  separated hash construction as W27.12.
- Reject size rollback, malformed digests, missing or extra proof nodes,
  altered prefixes, corrupted paths, and equal-size roots that disagree.
- Keep proof verification independent of signature verification. Callers must
  separately verify signed tree heads and pin the relevant authority and prior
  head before accepting a consistency result.

## Validation

The tests exhaustively exercise every old/new size pair for tree sizes 1–39,
then challenge changed-prefix, corrupted-path, rollback, malformed-input, and
equal-size cases.

## Assurance boundaries

A valid proof establishes append-only consistency between the two supplied
roots under the W27.12 hash construction. It does not prove that the log
published every event, authenticate observer identity, provide trusted time,
persist a verifier's pin, or prevent an authority from signing multiple
conflicting histories. Those require external publication, durable pinning,
independent gossip/witnesses, and governance controls.
