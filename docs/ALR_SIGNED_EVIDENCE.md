# IMIA-ALR Signed Evidence Authentication

This milestone adds detached Ed25519 signatures for evidence bundles. It is
separate from the bundle's SHA-256 integrity digest.

## Verify a signed bundle

The signer signs the ASCII hexadecimal value of the bundle's
`content_digest`. Rust canonicalization is aligned with Python's `json.dumps`
compact, sorted-key encoding, including its default ASCII escaping for
non-ASCII characters. A golden Unicode digest vector guards this contract. The verifier receives the trusted public key independently
of the bundle:

```bash
cargo test --manifest-path rust/independent_review/Cargo.toml
cargo build --manifest-path rust/independent_review/Cargo.toml --bin verify-alr-evidence-signature
rust/independent_review/target/debug/verify-alr-evidence-signature bundle.json TRUSTED_PUBLIC_KEY_HEX SIGNATURE_HEX
```

The verifier first validates the evidence bundle, recomputes its canonical
content digest, then verifies the Ed25519 signature over that digest.

## Trust and security boundaries

- The trusted public key must come from an operator-controlled trust store or
  another authenticated channel; never trust a key supplied only by the bundle.
- The signature establishes that the corresponding private key signed the
  digest. It does not establish the real-world identity or authority of the
  key holder.
- Key custody, rotation, revocation, signer authorization, and audit of key
  enrollment remain external governance responsibilities.
- A valid signature does not establish scientific truth, experimental
  reproducibility, or novelty. Synthetic evidence remains synthetic and
  human review remains mandatory.
- The private signing key is never accepted by the verifier and is not stored
  in the repository.
