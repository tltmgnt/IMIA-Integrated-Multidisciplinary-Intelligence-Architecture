# M79 — Persistent Review Ledger and Evidence-Version Binding Ω

## Implemented
- Schema v2 hash-chained adjudication ledger.
- Atomic JSON snapshot persistence via `save(path)`; verified loading via `load(path)`.
- SHA-256 content-version bindings for each reviewed evidence identifier.
- Explicit evidence-version-change audit events.
- Currentness assessment that distinguishes CURRENT, STALE, VERSION_UNVERIFIED,
  VERSION_UNBOUND, and NO_REVIEW.
- Fail-closed validation of digest format and exact evidence-ID coverage.

## Caller contract
The caller must calculate SHA-256 over the actual evidence bytes (or a canonical,
versioned evidence representation) and supply an exact map of evidence ID to digest.
The ledger validates format and binds the values; it cannot independently fetch or
authenticate the evidence source. A caller that reuses an evidence ID after changing
its content must supply the new digest, which makes the prior review stale.

## Persistence and security boundaries
Snapshots are written using a temporary file, fsync, and atomic replace. This is
local file persistence, not a multi-writer transactional database. File permissions,
backups, encryption, access control, and remote replication remain deployment duties.
A hash chain detects modifications relative to a retained trusted head; it does not
prevent full ledger replacement or authenticate reviewers. Use signatures and
trusted external checkpoints for those properties.

## Claim-state boundary
M79 does not add a promotion API. Adjudication may only produce
`PROPOSED -> UNDER_REVIEW`. Evidence changes require re-adjudication but do not
automatically prove a claim false or establish a theorem.
