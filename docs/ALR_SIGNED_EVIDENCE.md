# IMIA-ALR Signed Evidence Authentication

This milestone adds detached Ed25519 signatures for evidence bundles. It is
separate from the bundle's SHA-256 integrity digest.

## Verify a signed bundle

The signer signs the ASCII hexadecimal value of the bundle's
`content_digest`. Rust canonicalization follows the ALR producer's compact, sorted-key JSON
contract with ensure_ascii=False: non-ASCII text is emitted as UTF-8. The
Rust verifier and signature verifier share the same evidence_content_digest
implementation. A golden Unicode digest vector guards this contract. The verifier receives the trusted public key independently
of the bundle:

```bash
cargo test --manifest-path rust/independent_review/Cargo.toml
cargo build --manifest-path rust/independent_review/Cargo.toml --bin verify-alr-evidence-signature
rust/independent_review/target/debug/verify-alr-evidence-signature bundle.json TRUSTED_PUBLIC_KEY_HEX SIGNATURE_HEX
```

The verifier recomputes the canonical content digest, verifies the Ed25519
signature with strict verification, and then validates the complete evidence
bundle. A successful signature is not returned when bundle validation fails.
Hexadecimal key and signature inputs are decoded byte-wise; malformed Unicode
or non-hexadecimal input is rejected rather than panicking.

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

## Eventuality and test coverage (scoped inventory)

This is a component-scoped inventory, not a replacement for IMIA's canonical
Universal Eventuality Registry or CampaignEvidenceRegistry. Event identifiers
below are local to this verifier document and are not E001-E160 assignments.

| Local event | Trigger | Required disposition | Executable test |
|---|---|---|---|
| ALRSIG-001 | Correct key, signature, and valid bundle | Accept authentication and validated evidence | valid-signature test |
| ALRSIG-002 | Payload changed after signing | Reject | tampering regression test |
| ALRSIG-003 | Key/signature wrong length | Reject without panic | malformed-length test |
| ALRSIG-004 | Non-ASCII input with byte length matching hex length | Reject without panic | non-ASCII regression test |
| ALRSIG-005 | Invalid ASCII hex digit | Reject | invalid-hex regression test |
| ALRSIG-006 | Valid-length but untrusted public key | Reject | wrong-key regression test |
| ALRSIG-007 | Modified signature bytes | Reject | altered-signature regression test |
| ALRSIG-008 | Invalid bundle or stale content digest | Reject; no authenticated-valid result | underlying Rust evidence-verifier negative tests |
| ALRSIG-009 | Weak/non-canonical Ed25519 signature encodings | Strict verifier rejects | strict Ed25519 API; dedicated corpus pending |
| ALRSIG-010 | Trust-store key revoked, unknown, or identity mismatch | Caller must reject before trusting key | NOT IMPLEMENTED here; external governance |
| ALRSIG-011 | Key rotation/revocation during verification | Bind key snapshot/version to verification record | NOT IMPLEMENTED |
| ALRSIG-012 | Interruption, resource exhaustion, or persistence failure | Host records failure and retries/rejects without promotion | NOT IMPLEMENTED in this CLI |
| ALRSIG-013 | Cross-language digest disagreement | Preserve both digests and reject | golden Unicode vector; generated differential corpus pending |

### Lifecycle and evidence boundary

The verifier is a stateless validation operation. It does not own an experiment
lifecycle, durable event store, signer identity registry, key rotation system,
or recovery orchestration. It returns success only after strict signature
verification and full ALR bundle validation. A failed invocation is a rejection,
not an independently verified, independently reproduced, or governed transition.
Callers must retain input digests, exact tool/commit identity, trusted-key
provenance, failure disposition, and recovery attempts in existing
ResearchEventStore and CampaignEvidenceRegistry authorities.

### Coverage status

Implemented and regression-tested: malformed byte decoding, invalid hex, wrong
key, changed signature, and payload tampering. Strict Ed25519 verification is
implemented; the dedicated weak-key/encoding corpus is pending. Key enrollment,
signer identity, revocation, durable records, interruption recovery, independent
reproduction, and TECT-X governance remain explicit integration gaps.
Documentation rows are not counted as executable coverage.