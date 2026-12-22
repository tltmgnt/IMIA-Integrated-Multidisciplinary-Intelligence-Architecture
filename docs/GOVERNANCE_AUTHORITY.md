# Principal Key Lifecycle & Independent Audit Anchoring Ω

Milestone 13 extends signed governance with persisted principal key versions, revocation, rotation, and an adapter contract for independent audit-chain anchoring.

## Principal lifecycle

- Each configured principal has a SHA-256 key fingerprint, monotonically increasing key version, role set, and revocation state in SQLite.
- Attestation payloads include `key_version`; signatures are bound to that version.
- Revocation is persisted and rejects subsequent attestations.
- Rotation replaces the active key, increments its version, clears revocation, and invalidates signatures made under the previous key.
- The active key fingerprint, version, and revocation state are rechecked inside the signed-review transaction to reduce lifecycle races.
- Key bytes are still supplied by deployment configuration and held in process memory. The database stores only the fingerprint.

**Operational trust boundary:** `rotate_principal` and `revoke_principal` are administrative control-plane methods. This prototype does not authenticate the operator invoking those methods. Production must expose them only behind a separately authenticated, authorized administrative service, ideally with dual control.

## Independent audit anchoring

`anchor_audit(anchor_client)` publishes the current verified chain sequence and head hash through a client implementing `anchor(sequence, head_hash)`. The client must identify itself with `service_id` and return a JSON-safe receipt. Receipts are stored locally.

`verify_anchor(receipt_verifier)` delegates receipt validation to a caller-supplied verifier. The verifier should validate the receipt cryptographically against the independent provider's public verification mechanism and confirm the exact sequence and head hash.

This is an integration contract, not a live provider integration. The repository code does not contact a timestamping authority, transparency log, cloud KMS, or blockchain. A caller can supply a fake anchor or verifier; deployment must pin and independently validate the provider.

## Identity and hardware security

HMAC still demonstrates shared-secret possession, not a verified human identity, institutional affiliation, or non-repudiation. No OIDC/SAML identity provider, WebAuthn, smart card, TPM, HSM, or managed KMS is integrated in this milestone. Those require a provider-specific adapter and deployment credentials.

## Audit properties and limitations

- Local audit records remain hash-chained and protected from ordinary UPDATE/DELETE operations by SQLite triggers.
- External anchoring can make later rewriting detectable if the independent provider retains and validates the checkpoint.
- Local database replacement, privileged tampering before anchoring, malicious anchor providers, and compromised application processes remain risks.
- Key revocation does not erase prior attestations; it prevents future use of the revoked principal credential.

## Validation status

Twelve unit tests are authored, including revocation, key rotation, old-key signature rejection, and external anchor receipt verification. They have not been executed in this implementation session. CI must be checked on the pull request before merge.
