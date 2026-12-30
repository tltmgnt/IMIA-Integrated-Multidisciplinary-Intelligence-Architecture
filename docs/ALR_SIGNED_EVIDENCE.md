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

| Local event | Trigger | Required disposition | Executable test | Current status |
|---|---|---|---|
| ALRSIG-001 | Correct key, signature, and valid bundle | Accept authentication and validated evidence | valid-signature test | NOT_TESTED at latest head |
| ALRSIG-002 | Payload changed after signing | Reject | tampering regression test | NOT_TESTED at latest head |
| ALRSIG-003 | Key/signature wrong length | Reject without panic | malformed-length test | NOT_TESTED at latest head |
| ALRSIG-004 | Non-ASCII input with byte length matching hex length | Reject without panic | non-ASCII regression test | NOT_TESTED at latest head |
| ALRSIG-005 | Invalid ASCII hex digit | Reject | invalid-hex regression test | NOT_TESTED at latest head |
| ALRSIG-006 | Valid-length but untrusted public key | Reject | wrong-key regression test | NOT_TESTED at latest head |
| ALRSIG-007 | Modified signature bytes | Reject | altered-signature regression test | NOT_TESTED at latest head |
| ALRSIG-008 | Signed bundle fails semantic validation | Reject; no authenticated-valid result | signed-invalid-bundle regression test | NOT_TESTED at latest head |
| ALRSIG-009 | Weak/non-canonical Ed25519 key/signature encodings | Strict verifier rejects | weak-key regression test; broader corpus pending | NOT_TESTED at latest head |
| ALRSIG-010 | Trust-store key revoked, unknown, or identity mismatch | Caller must reject before trusting key | NOT IMPLEMENTED here; external governance | NOT_IMPLEMENTED |
| ALRSIG-011 | Key rotation/revocation during verification | Bind key snapshot/version to verification record | NOT IMPLEMENTED | NOT_IMPLEMENTED |
| ALRSIG-012 | Verifier timeout/unavailability or event-store persistence failure | Record classified rejection when storage is writable; if storage fails, raise and do not return success | `tests/test_alr_signed_evidence_audit.py` | PARTIALLY IMPLEMENTED; crash/resource recovery remains open |
| ALRSIG-013 | Cross-language digest disagreement | Preserve both digests and reject | golden Unicode vector; generated differential corpus pending | NOT_TESTED at latest head |

### Lifecycle and evidence boundary

The Rust verifier remains a stateless validation operation. The companion host
adapter in `src/imia/alr_signed_evidence_audit.py` invokes it and records accepted
and rejected attempts in the existing `ResearchEventStore` hash chain. It records
input/signature/key fingerprints, verifier commit, process outcome and output
digests without storing raw signature or private-key material. A successful
return requires both the Rust authenticated-and-semantically-valid verdict and
a verified durable event append. The adapter does not own a signer identity
registry, key rotation system, external audit anchor, or TECT-X transition.
`CampaignEvidenceRegistry` remains authoritative for independent-reproduction
records and claim dependencies.

### Coverage status

Latest-head execution is pending. The host adapter adds executable tests for
durable accepted/rejected event recording, timeout, unavailable verifier, and
persistence failure. Key enrollment/authorization/rotation/revocation and
external governance remain NOT_IMPLEMENTED; crash/resource recovery and
independent external audit anchoring remain incomplete. No event is marked PASS
until the latest head's focused workflow completes successfully.

| Dimension | Latest-head PASS | Applicable local events | Status |
|---|---:|---:|---|
| Detection | 0 | 13 | NOT_TESTED / NOT_IMPLEMENTED |
| Classification | 0 | 13 | NOT_TESTED / NOT_IMPLEMENTED |
| Handling | 0 | 13 | NOT_TESTED / NOT_IMPLEMENTED |
| Evidence persistence | 0 | 13 | IMPLEMENTED in host adapter; NOT_TESTED at latest head |
| Recovery | 0 | 13 | NOT_IMPLEMENTED in this component |
| Governance | 0 | 13 | NOT_IMPLEMENTED in this component |

With the required multiplicative coverage model, C_Ω is currently 0 because
recovery coverage is 0/13. This is a scoped statement about this verifier, not
a repository-wide event-coverage score. Documentation does not count as
executable coverage. Recompute these values only after exact-head test evidence
is available.


## ALR-02 durable audit integration

The companion host adapter `src/imia/alr_signed_evidence_audit.py` now wraps the
existing Rust signature CLI and appends both accepted and rejected verification
attempts to `ResearchEventStore`. It verifies the event chain before and after
the append, records a key fingerprint and signature digest rather than raw key
or signature text, and refuses to return success if durable persistence fails.

See [docs/ALR_SIGNED_EVIDENCE_AUDIT.md](ALR_SIGNED_EVIDENCE_AUDIT.md) and
[tests/test_alr_signed_evidence_audit.py](../tests/test_alr_signed_evidence_audit.py).
The adapter is an audit integration, not a key lifecycle manager. Key
enrollment, role authorization, rotation, revocation, anti-rollback protection,
external audit anchoring, TECT-X governance, and independent reproduction
remain separate obligations.


### ALR-03 trusted signer policy binding

The host audit adapter now provides `verify_and_record_alr_evidence_with_trust_policy`, which evaluates the authority-signed signer policy and required scope before calling the Rust detached-signature verifier. Accepted and policy-denied attempts bind the policy generation and digest to the ResearchEventStore event. See [ALR trusted-key lifecycle](ALR_TRUSTED_KEY_LIFECYCLE.md). Exact-head CI and independent reproduction remain pending.
