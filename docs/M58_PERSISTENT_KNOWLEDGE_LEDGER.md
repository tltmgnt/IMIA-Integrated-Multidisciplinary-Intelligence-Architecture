# M58 — Persistent Scientific Knowledge Registry & Auditable Decision Ledger Ω

M58 adds a SQLite-backed event ledger for the M57 claim lifecycle. Claim
registrations, evidence submissions, and revocations are persisted as ordered
events. Current state and decision history are reconstructed by replaying the
event stream whenever the registry is opened.

## Guarantees implemented

- State and decision history survive process restarts.
- Each mutation is one database transaction and is appended as a new event.
- Event payloads use canonical JSON and a SHA-256 hash chain.
- Startup and `verify()` check sequence continuity, canonical payload encoding,
  previous-hash linkage, and event hashes.
- Database triggers reject ordinary row updates and deletions.
- Revocations are replayed and reevaluated through M57; dependent claims cannot
  silently return to a reviewed-candidate state after a dependency is revoked.
- Invalid commands are validated against a reconstructed candidate state before
  their event is committed.

## Event model

`register`, `submit`, and `revoke` are the only accepted event types.
The event stream is authoritative; there is no separately mutable status
snapshot. `history(claim_id)` exposes the replayed M57 decision sequence.

## Limits and interpretation

This is a local persistence and consistency mechanism, not cryptographic
identity authentication, a trusted timestamp, independent scientific
reproduction, or a proof that a claim is true. The hash chain detects alteration
when an earlier event is changed without consistently rebuilding all later
hashes. A party able to rewrite the entire database can recompute the chain;
stronger tamper evidence requires exporting and independently anchoring the
head hash. SQLite triggers are an application-level guard, not an immutable
storage boundary.

A `REVIEWED_CANDIDATE` remains the M57 lifecycle label. It must not be described
as a theorem proof, externally authenticated result, or validated solution to a
Millennium Prize Problem.

## Tests

Run:

```bash
python -m pytest tests/test_m58_persistent_knowledge_ledger.py
```
