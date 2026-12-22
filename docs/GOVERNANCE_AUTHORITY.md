# Mandatory Governance Enforcement & Tamper-Evident Audit Ω

This milestone strengthens the signed-attestation prototype with mandatory signed-review enforcement once a `GovernanceAuthority` is installed, replay rejection, and a hash-chained audit ledger.

## Enforcement

- `TemporalRegistry(path, require_signed_reviews=True)` blocks the legacy `review(node, approved)` method.
- Constructing `GovernanceAuthority` also enables this guard on the registry instance.
- The signed authority path rechecks the current artifact version and digest inside an immediate SQLite write transaction.
- Approval re-evaluates stale dependency closure and the dependency gate before changing the review state.
- Exact duplicate signed payloads are rejected as replay attempts.
- A new registry instance must be configured with `require_signed_reviews=True` at construction. The authority constructor's in-memory switch alone does not persist across process restarts.

## Tamper-evident audit

Every accepted signed review appends a hash-linked audit record in the same SQLite transaction as the attestation and registry transition. SQLite triggers reject ordinary UPDATE and DELETE operations against the audit table. `verify_audit()` checks the complete chain and reports the first failed sequence.

This is tamper-evident, not tamper-proof: a privileged database administrator can drop triggers, rewrite the database, or replace the entire file. Production deployments should periodically anchor chain-head hashes in an independently controlled, append-only external system.

## Identity and key-management limitations

HMAC-SHA256 confirms possession of a shared secret. It does not independently establish a person's identity, institutional affiliation, authorization, or non-repudiation. Principal keys remain supplied by the deployment and held in process memory. External identity-provider integration, hardware-backed keys, managed rotation/revocation, and external audit anchoring remain future work.

## Validation

Nine unit tests are authored for signed approval, signature tampering, role/evidence binding, future timestamps, stale versions, expired evidence, unsigned-path blocking, replay rejection, and audit-chain behavior. They have not been executed in this implementation session; CI status must be checked on the pull request.
