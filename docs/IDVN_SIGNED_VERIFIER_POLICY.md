# IDVN root-signed verifier policy integration

## Purpose

PR #1184 connected IDVN evidence to audited IRRL dispositions and signed
verifier receipts. Its remaining trust boundary was that implementation-lane
public keys were supplied directly by the caller. This increment adds a bridge
to the existing W27.3 root-signed, hash-linked policy history.

## Runtime contract

`resolve_idvn_verifier_keys` verifies the complete oldest-to-newest signed
policy history using a caller-pinned Ed25519 root public key. It then resolves
only keys referenced by implementation-lane signed receipts and requires:

- unique key ID and Ed25519 algorithm;
- explicit `independent_implementation` scope;
- timezone-aware activation and expiry boundaries;
- no effective revocation at the caller-supplied verification time; and
- a valid 32-byte Ed25519 public key.

`assess_discovery_network_with_signed_policy` passes the resolved keys into
the existing IRRL-bound trusted-authority assessment. External reproduction
continues to use its own verifier-key and organization registries; one lane
cannot satisfy another.

## Fail-closed behavior and limitations

Invalid policy history, missing keys, scope mismatch, malformed key material,
or effective revocation blocks assessment. No fallback to caller-supplied raw
implementation keys is performed by this entry point.

The root signature authenticates policy bytes only to the caller-pinned key.
The root owner's real-world identity, key custody, organization independence,
and trusted time are not established. The caller must durably pin the latest
policy sequence and digest to prevent replay of an older valid prefix; this
adapter reports `anti_rollback_state_persisted=false`. A signed receipt still
does not prove that execution occurred or that a scientific claim is true.


## Continuous integration

The focused `IDVN signed verifier policy` workflow runs the policy resolver adversarial tests and the existing IDVN/IRRL integration contract tests on relevant pull-request changes and pushes to this implementation branch.
