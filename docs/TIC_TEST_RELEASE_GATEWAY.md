# TIC dual-control test release gateway

The release gateway is a small, fail-closed application-layer gate for the
frozen test inventory. It requires a short-lived token signed independently
by the custodian and evaluator, verifies the exact inventory SHA-256, and
confines the resolved inventory, frozen split manifest, and candidate artifact
to a configured release root. Resolved paths are checked after symlink
resolution and must identify regular files. Artifact bytes are read from
validated open file descriptors (using no-follow semantics for the final path
component where supported), avoiding a second pathname lookup after validation.
The release tree must remain immutable to untrusted writers; directory-level
ACLs are still necessary to address parent-component races. The token is
consumed in a SQLite transaction with a unique token ID; reuse is rejected.

## API

Install the existing optional dependencies:

```sh
pip install -e ".[annotation-test]"
```

The Python API is in `scripts/tic_test_release_gateway.py`:

- `issue_release_token(...)` signs a fixed token payload with separate
  custodian and evaluator Ed25519 private keys.
- `release_inventory(...)` verifies both signatures, checks the validity
  interval and inventory digest, then atomically consumes the token before
  returning the inventory bytes.

Provision private keys out of band. Keep the gateway database and release
root (including the split and candidate artifacts) writable/readable only by
the service identity. Use a single authoritative
SQLite database on a supported local filesystem. For multi-host deployment,
move the consume operation to one central transactional service with a unique
constraint on token ID.

## Security boundary

This is not a sandbox or an OS access-control boundary. It only controls
callers that use this API. Anyone who can directly read the file, database,
backup, or host can bypass the gateway, copy the inventory, or alter local
state. Production deployment must deny developers direct access to the
release root, enforce service-only reads using OS/object-store ACLs, protect
the database and backups, and export immutable access logs to an independent
system. A database rollback or fork can permit replay; SQLite uniqueness is
only global among callers using the same authoritative database.

The token binds split ID, inventory digest, candidate digest, custodian and
evaluator identities, and a bounded validity interval. The gateway does not
itself verify the candidate against the signed evaluation ledger or prove
that the candidate is scientifically valid; upstream preregistration and
ledger validation remain required. Successful release proves only that this
gateway accepted and consumed a dual-signed token for these bytes.
