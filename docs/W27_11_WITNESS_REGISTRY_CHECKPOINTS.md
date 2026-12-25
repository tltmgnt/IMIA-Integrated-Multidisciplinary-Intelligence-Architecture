# W27.11 — Witness-Registry Transparency Checkpoints

## Objective

Bind each governed witness-registry generation to an authority-signed, hash-linked checkpoint. A verifier receives the ordered genesis-to-head checkpoint history and rejects omissions, reordering, replay, stale heads, altered checkpoints, authority substitution, and forked links.

## Checkpoint contract

- Schema: `imia.w27-11-witness-registry-checkpoint.v1`.
- Each checkpoint binds registry ID, checkpoint generation, registry generation, registry SHA-256, previous checkpoint SHA-256, authority-key fingerprint, registry issue time, and event type.
- The genesis checkpoint binds registry generation 1 and the all-zero previous digest.
- Every later checkpoint advances exactly one generation and links the prior checkpoint digest.
- Ed25519 signatures cover the canonical checkpoint body and its digest.
- Only `snapshot` and `revocation` event labels are accepted; the label is descriptive and does not itself prove an operational revocation action.

## Verification

`verify_registry_checkpoint_chain` verifies a complete ordered chain from genesis, including exact field sets, contiguous generations, link integrity, authority fingerprint, digest, and signature. `verify_evidence_with_checkpoint_chain` additionally requires the supplied signed registry to match the exact generation and digest committed by the chain head before checking witness evidence.

A verifier must retain a locally pinned minimum generation or trusted checkpoint digest to detect rollback across separate invocations. A self-consistent older chain alone cannot reveal that a newer chain exists.

## Assurance boundary

This is a verifiable hash chain over caller-supplied history, not a public or independently witnessed transparency log. It does not prove that history was published, globally available, complete outside the supplied sequence, or timestamped by a trusted clock. The caller-pinned authority key does not authenticate real-world authority identity. External log witnesses, trusted timestamps, independent key custody, checkpoint gossip/consistency proofs, and durable verifier high-water storage remain deployment requirements. No registry, claim, or scientific state is automatically mutated.

## Acceptance criteria

- Genesis and consecutive registry generations create valid signed checkpoints.
- Omission, reordering, duplication, replay, broken links, forked history, tampering, and wrong authority fail closed.
- A minimum generation rejects stale checkpoint histories.
- Evidence verification rejects a registry that differs from the exact chain head.
- Results explicitly report that external transparency and trusted time are not established.

## Progress

- Output ID: W27.11
- Implementation: submitted for review
- Validation: pending exact-head CI
- Files: `src/imia/w27_11_witness_registry_checkpoints.py`, `tests/test_w27_11_witness_registry_checkpoints.py`, this document, roadmap entry
