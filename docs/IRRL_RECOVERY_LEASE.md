# IRRL-Ω cross-process recovery lease

IRRLRecoveryLease serializes startup/maintenance recovery workers that share
the same SQLite database. Acquisition uses BEGIN IMMEDIATE as the arbitration
point. Each successful acquisition receives a monotonically increasing fencing
token. An expired lease can be taken over, but a stale owner cannot renew or
release the successor's lease. Release expires the row instead of deleting it,
so the next acquisition increments the previous fencing token rather than
restarting at token 1. Lease history is retained as the token high-water mark.

## Contract

- One active owner per lease name and shared SQLite database.
- Explicit TTL; owners must renew before expiry during long maintenance operations.
- assert_current() checks owner, token, and expiry before a protected phase.
- Fencing tokens increase on every takeover, allowing downstream writers to
  reject work from stale owners.
- Release is conditional on the exact owner and fencing token.
- A failed acquisition or lost lease must stop recovery; never continue optimistically.

## Deployment boundary

This coordinates processes only when all workers use the same SQLite database
on storage with correct SQLite locking semantics. It is not a distributed lock
across independent databases, unreliable network filesystems, or regions.
Multi-host deployments require a transactional coordination service with leases
and fencing tokens.

The primitive is intentionally separate from IRRLStartupRecovery. The startup
composition must acquire it before invoking recovery, renew it during long
recovery, assert ownership before registry writes, and release it in a finally
block. Recovery remains fail-closed if lease ownership is lost. The fencing
token must be propagated to any shared durable writer if workers can outlive
lease expiry.

The lease is operational coordination, not evidence authenticity and not a
scientific claim transition. It never promotes or alters TECT-X claim status.
