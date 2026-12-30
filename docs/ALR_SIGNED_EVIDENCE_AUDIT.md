# ALR-02 — Durable signed-evidence verification audit

## Objective

Extend the detached Ed25519 verifier with a durable audit boundary. Reuse
`ResearchEventStore`; do not create a parallel event registry or key registry.

## Contract

The adapter invokes the existing Rust `verify-alr-evidence-signature` CLI
without a shell, with a bounded timeout. It records both accepted and rejected
attempts as append-only events in the existing per-session hash chain. The
record includes the bundle-byte digest, signature digest, trusted public-key
fingerprint, caller-supplied key ID, verifier commit, process exit status,
failure classification, and output digests. It never persists private keys,
raw signature bytes, or raw public-key text.

A successful return requires:
1. The Rust CLI exits successfully.
2. Its JSON result explicitly reports strict Ed25519 authentication and a
   semantically valid ALR evidence bundle.
3. The existing ResearchEventStore chain verifies before append.
4. The new event is durably appended and the chain verifies afterward.

If durable persistence fails, the adapter raises; it does not return a
successful authenticated result without an audit event. Failed attempts are
recorded when the event store remains writable.

## Authority and trust boundaries

- The caller resolves the public key from an independently governed trust
  source. `trusted_key_id` is an audit label, not proof of identity.
- This increment does not implement key enrollment, rotation, revocation,
  anti-rollback policy heads, or signer authorization. Reuse the repository's
  approved trust authority when those are implemented; do not infer ACTIVE
  status from a valid signature.
- ResearchEventStore provides a local append-only hash chain and SQLite
  consistency checks. It is not an independent external audit anchor against
  a privileged database administrator.
- TECT-X remains the claim/evidence governance authority. This adapter does
  not register evidence, promote claims, authorize transitions, or assert
  scientific truth.
- ALR synthetic outputs remain synthetic. A cryptographic signature does not
  prove physical measurement, scientific truth, novelty, or reproducibility.

## Eventualities

| Condition | Required disposition | Executable coverage |
|---|---|---|
| Valid signature and valid bundle | Persist ACCEPTED event before return | valid/reopen test |
| Invalid signature or bundle | Persist REJECTED event | rejection test |
| Multiple attempts | Extend existing event hash chain | multi-attempt test |
| Malformed key/signature text | Record only safe digests/absence | malformed-input test |
| Missing bundle | Persist classified rejection | missing-input test |
| Corrupt existing event chain | Block append and success reporting | corruption test |
| Verifier timeout or unavailable | Persist classified rejection if store writable | timeout and unavailable-verifier tests |
| Event-store write failure | Raise; never return success | injected persistence-failure test |
| Key rotation/revocation/rollback | Defer to governed trust-policy integration | not implemented |
| Crash between verification and persistence | No success returned; retry is a new auditable attempt | architectural boundary |

## Verification status

Implementation is proposed on the PR branch. Tests must pass at the exact
head, and a clean-checkout reproduction remains required. This component does
not establish independent external audit anchoring or key lifecycle governance.


## ALR-03 policy-bound verification integration

`verify_and_record_alr_evidence_with_trust_policy` now resolves the signer through the authority-signed ALR policy before invoking the Rust verifier. It binds policy ID, generation, immutable policy digest, key ID, required scope, caller-supplied evaluation time, key fingerprint when authorized, and authorization outcome into the existing ResearchEventStore event. A policy-denied attempt is durably recorded as `TRUST_POLICY_DENIED` without invoking the Rust verifier. The caller must retain the full policy snapshot in its governed archive and independently pin the authority key and anti-rollback high-water mark. The recorded digest identifies the exact snapshot; it does not make the local SQLite journal an external trust anchor.
