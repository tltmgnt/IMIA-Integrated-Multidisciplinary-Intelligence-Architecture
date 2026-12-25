# W27.1 — Signed reproduction provenance attestations

**Implementation:** Ed25519 envelope API and regression tests submitted; exact-head CI pending.

## Purpose

W26.14–W26.17 provide content-bound release, package, execution and environment records. Those hashes detect byte or record changes but do not prove who produced the record. W27.1 adds an optional Ed25519 signature envelope binding the W26.17 environment snapshot and W26.15 execution evidence to a signing key.

## API

- \`create_signed_reproduction_attestation(...)\` validates embedded snapshot and execution-evidence digests, builds a canonical payload, fingerprints the Ed25519 public key, and signs the payload.
- \`verify_signed_reproduction_attestation(...)\` checks the signature, public-key fingerprint, expected key identifier (when supplied), and exact snapshot/evidence bindings.
- The caller supplies the private key for signing and independently trusted public key for verification. Cryptography is optional; importing the module does not require it.

## Security and epistemic boundaries

A valid signature establishes that the holder of the corresponding private key signed the exact bound payload, assuming the cryptographic implementation and key are sound. It does not prove who controls the key, the key owner's organizational role, reviewer independence, trusted time, host identity, environment isolation, that dependencies were installed from the lock file, or scientific truth. The public key and its owner/key-role mapping must be obtained and authorized through an independent trust channel. Key rotation, revocation, hardware-backed custody and timestamp authority are not implemented.

The API labels execution as authenticated by key only. It deliberately leaves key-owner identity, host identity, trusted timestamp and scientific truth unestablished.

## Tests

Tests cover sign/verify success, evidence substitution, wrong key/key identifier, signature tampering, and malformed record digest rejection. Tests skip when the optional cryptography dependency is unavailable.
