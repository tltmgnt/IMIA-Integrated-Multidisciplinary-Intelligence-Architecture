# W8.12 — Durable approval-registry recovery

## Contract

`ApprovalRegistry.recovery_snapshot()` exports signed approval records and the complete hash-chained lifecycle event history, authenticated together by a snapshot-level HMAC. It never exports the HMAC signing key.

`ApprovalRegistry.from_recovery_snapshot(...)` requires the host to supply the signing key, approver authorization callback, and optional clock. Restore first verifies the snapshot-level HMAC, then verifies the snapshot schema, exact fields, event sequence/hash chain, issuance-to-record correspondence, every record HMAC, and lifecycle transitions. The keyed snapshot authenticator prevents an attacker from deleting or rewriting lifecycle events and merely recomputing the unkeyed event-chain digests. The resulting registry preserves ISSUED, CONSUMED, REVOKED, and EXPIRED states. It does not reactivate a terminal approval.

## Security boundary

The snapshot is tamper-evident only when checked against a host-held signing key and trusted backup. The key is not serialized and must be managed outside the repository/database. The authorization callback remains host-supplied and governs future issuance/revocation; historical signatures prove integrity under the key, not the real-world identity of an approver. A compromised signing key or privileged rewrite of both snapshot and key remains outside this mechanism.

Restore performs no action dispatch. An approval is not evidence that an action was executed, and passing software tests do not establish scientific or mathematical truth.
