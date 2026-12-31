# W27.3 — Signed trust-policy snapshots and revocation history

## Purpose

W27.2 evaluates a caller-supplied key registry but does not authenticate its publisher or preserve a verifiable rotation/revocation history. W27.3 adds root-signed, content-addressed policy snapshots and a hash-linked history verifier.

## Contract

- A configured Ed25519 root signs the canonical policy snapshot.
- Each snapshot binds a W27.2 policy, positive sequence, timezone-aware issue/expiry interval, and predecessor SHA-256 digest.
- Verification checks exact snapshot bytes, root signature, explicit validity time, minimum sequence and caller-pinned predecessor.
- History verification requires contiguous sequence and hash links, monotonic timezone-aware issue times, and no future-dated snapshots. It preserves every prior key identifier and key material and prevents a recorded revocation from being cleared or moved later. Historical snapshots are signature-checked at their signed issue time; the latest snapshot must remain active at the caller-supplied verification time.
- Revocation history is append-only in the verified chain. Scope changes remain visible in each root-signed policy version.

## API

- `create_signed_policy_snapshot(...)`
- `verify_signed_policy_snapshot(...)`
- `verify_signed_policy_history(...)`

The history verifier expects oldest-to-newest snapshots and checks the whole supplied chain. A verifier must persist and pin the latest accepted sequence and digest outside this module; otherwise a valid older prefix can be replayed. Root public-key provisioning and root rotation are external.

## Security and scientific limits

A valid signature authenticates bytes relative to the configured public key; it does not authenticate the real-world root owner or establish organizational authority. Caller-supplied verification time is not a trusted timestamp. This module does not provide transparency gossip, quorum approval, hardware custody, online revocation distribution, durable anti-rollback storage, host identity, sandboxing, independent reproduction or scientific truth.

## Validation

Unit tests cover valid signatures, policy tampering, wrong root, validity windows, predecessor/sequence pinning, history continuity, monotonic issue times, historical expiry, revocation monotonicity, key deletion and key-material substitution. The focused IDVN signed-policy workflow passed on head `5bbd637f56396b8331be4c3872daf29b01967e3a`; this is focused software-test evidence, not independent reproduction or a theorem proof.
