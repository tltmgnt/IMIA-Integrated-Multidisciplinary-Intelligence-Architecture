# W8.13 — Session Approval-Registry Recovery

## Integration

`ResearchSessionRecovery` can now checkpoint an `ApprovalRegistry` in the same
SQLite transaction as the session, scheduler, and learning-ledger snapshots.
The snapshot is bound to the session event-chain count and head digest and also
retains the registry's own HMAC-protected recovery envelope.

## Trust boundary

The signing key is never serialized. Restoring a session with an approval
checkpoint requires the host to supply both the original signing key and an
approver-authorization callback. An optional host clock can be supplied for
deterministic expiry handling. Missing host trust inputs fail closed before the
session is installed in the orchestrator.

The registry's lifecycle is restored exactly: consumed, revoked, and expired
approvals are not reactivated. A restored approval registry is returned as a
separate object; callers must explicitly inject/use it in their policy layer.
This change does not grant approvals or resume external actions.

## Validation

Tests cover successful consumed-approval restoration, refusal without host
trust inputs, tampered checkpoint rejection, and deletion of a prior approval
snapshot when checkpointing without a registry. Software tests validate
persistence and lifecycle behavior; they do not prove that an external action
did or did not occur during a crash.
