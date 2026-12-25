# W27.14 — Pinned signed tree-head extension verifier

## Purpose

W27.12 supplies signed tree heads and inclusion proofs; W27.13 supplies
append-only consistency proofs. W27.14 composes them into one non-mutating
acceptance operation against a verifier-held checkpoint pin.

## Verification contract

1. Require both heads to identify the expected log.
2. Require the supplied previous head digest to equal the durable pin provided
   by the caller.
3. Verify both Ed25519 signatures against the caller-pinned authority key.
4. Require the new head to directly reference the pinned previous head digest.
5. Enforce a caller-supplied minimum accepted tree size and strict growth.
6. Verify the Merkle consistency proof from the previous root/size to the new
   root/size.
7. Return the accepted digest and size with `pin_update_required=true`.

The verifier never writes or advances the pin. The caller must atomically and
durably persist the returned new digest/size only after its own acceptance
transaction succeeds.

## Tests

Adversarial tests cover a valid extension, wrong durable pin, wrong log,
authority substitution, signature/digest tampering, corrupt consistency proof,
rollback floor, and a new head that does not directly extend the pinned head.

## Assurance limits

This composes cryptographic checks; it is not durable pin storage, a public
transparency service, gossip, trusted time, identity authentication, or a
guarantee that all events were submitted. A valid result is conditional on the
integrity of the caller's stored pin and authority-key provisioning.
