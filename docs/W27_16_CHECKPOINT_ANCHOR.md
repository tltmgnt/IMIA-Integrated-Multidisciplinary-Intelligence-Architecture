# W27.16 — Independent anchoring of witnessed Merkle checkpoints

## Purpose

W27.15 persists a signed Merkle checkpoint locally and compares it with an
independent pin supplied by its caller. W27.16 bridges that checkpoint identity
to the W27.5 signed append-only compare-and-swap anchor protocol.

## Design

A checkpoint state digest canonically binds:
- log identifier;
- pinned Ed25519 tree-head authority fingerprint;
- signed tree-head digest;
- Merkle tree size; and
- Merkle root.

The anchor namespace is separately derived from the log identifier and
authority-key fingerprint. The anchor's monotonic sequence counts accepted
checkpoint receipts, not Merkle leaves. This distinction is necessary because
a transparency log may append multiple leaves between published checkpoints.

For genesis, the adapter verifies the signed initial head; operators must
authenticate that initial head out of band. For later updates, it verifies
W27.14 signed-head continuity and W27.13 Merkle consistency before creating a
W27.5 exact-next-sequence signed request. The independent anchor returns a
signed receipt. Receipt verification binds the request ID, request-payload
digest, namespace, prior anchor sequence/digest, next sequence and checkpoint
state digest.

## API

- `checkpoint_anchor_domain(...)`: derive the log/authority-specific anchor namespace.
- `checkpoint_state_digest(...)`: verify and hash a complete signed checkpoint identity.
- `create_checkpoint_anchor_request(...)`: validate genesis or a Merkle extension and prepare a W27.5 CAS request.
- `verify_checkpoint_anchor_receipt(...)`: verify the service signature and exact request/checkpoint binding.

The adapter prepares and verifies requests/receipts; it does not itself deploy
or administer the anchor. The caller submits the request to a separately
administered W27.5/W27.6 service and independently retains the receipt.

## Validation

Tests exercise genesis anchoring, a multi-leaf Merkle extension, signed receipt
verification, request/receipt tampering, wrong-log rejection, stale external
checkpoint pins, and anchor history verification.

## Limits

The W27.5 SQLite service remains a reference backend. Cryptographic signatures
do not prove independent administration, operator identity, trusted time,
provider retention, or public gossip. The initial checkpoint still needs
out-of-band authentication. A valid receipt proves only that the configured
service key signed the stated CAS transition; it does not prove event
completeness, prevent all administrator-level tampering, or establish
scientific truth.
