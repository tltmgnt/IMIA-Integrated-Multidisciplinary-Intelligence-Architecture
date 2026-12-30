# ALR Durable Scheduler — Recovery and Replay Plan

1. Open the existing ResearchEventStore using the same lab/session identity.
2. Verify the event-store chain before replay.
3. Replay scheduler events in sequence and validate event-specific semantic preconditions.
4. On any integrity or semantic mismatch, expose a read-only quarantine result; do not append repairs to the corrupted stream.
5. Preserve the original database, offending event, digests, exact commit, and diagnostic as immutable recovery evidence.
6. A correction must be a new linked successor record or a separately governed replacement session; it must not erase or rewrite the original negative result.
7. Retry creation only with the original idempotency key and exact request digest. A reused key with a different request is a conflict.
8. Operator-authorized recovery, supersession, archival, and retention are not implemented by this scheduler. Until those capabilities are integrated with TECT-X, the CampaignEvidenceRegistry, and host authorization, recovery requiring them remains BLOCKED.

## Restart acceptance

A clean restart must reconstruct the same reservation view and verify the same event head. A failed verification must not return a normal reservation list as though the journal were healthy.
