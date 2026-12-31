# UEEE E145-E160 operations lifecycle adapter

**Status:** Implemented in branch; exact-head validation pending. This document describes the Python observation adapter, not complete six-dimensional event coverage.

## Canonical scope

The adapter implements the canonical operations/concurrency/lifecycle slice:

| Event | Runtime contract |
|---|---|
| E145 | Stable idempotency key plus input digest; exact duplicate is idempotent |
| E146 | Conflicting input digest for an experiment/key is rejected |
| E147 | Optimistic version mismatch is recorded as a conflict |
| E148 | Partial-write observation records transaction phase and rollback result |
| E149 | Restart observation binds execution and durable checkpoint identities |
| E150 | Storage outage records an explicit retry policy and attempt |
| E151 | Quota exhaustion requires measured usage above the declared limit |
| E152 | Evidence corruption requires differing expected/observed digests |
| E153 | Cancellation preserves reason and partial-evidence reference |
| E154 | Supersession preserves successor and lineage references |
| E155 | Abandonment preserves branch identity and unresolved gaps |
| E156 | Verifier change requires prior/new versions and revalidation scope |
| E157 | Schema migration preserves source/target versions and compatibility result |
| E158 | Invalid historical evidence triggers claim reassessment |
| E159 | Retention decision requires a policy and authorization reference |
| E160 | Failed recovery preserves incident evidence and blocks dependent claims |

## Persistence and authority boundaries

- Uses the existing `ResearchEventStore`; no parallel event database or registry is introduced.
- Events are append-only, digest-linked, and idempotent by observation identity.
- E145 additionally deduplicates a repeated experiment/idempotency-key/input-digest tuple. A different digest under the same tuple is rejected and must be represented as E146.
- Missing experiment, source-component, or full source-commit context marks an observation orphaned and blocks dependent promotion.
- E159 only records a governed retention decision. It does not archive or delete bytes; authorization and host execution remain external.
- E148 records a rollback/recovery observation. Atomicity is provided only by the existing ResearchEventStore append transaction; it does not claim to repair arbitrary external databases.
- E149/E152/E156/E157/E158/E160 record recovery or revalidation requirements. They do not restore artifacts, migrate live stores, verify a new proof, or promote claims.
- No event changes a claim state, establishes scientific truth, or substitutes for TECT-X authorization.

## Validation plan

The focused test module covers all sixteen catalog IDs, required facts, invalid version/quota/digest/schema conditions, E145 idempotency and collision handling, orphan blocking, retention non-execution, and E160 dependent-claim blocking. Exact-head Ruff and pytest results must be inspected before any event is counted as tested. A passing unit test does not establish production runtime coverage, independent reproduction, or TECT-X acceptance.


## Atomic idempotency follow-up

The append-once path now reserves an event identity, compares its evidence
fingerprint, validates the current hash chain, assigns the next sequence and
predecessor digest, inserts the event, and advances the session head under one
SQLite `BEGIN IMMEDIATE` transaction. This removes the read-then-append race
for duplicate observations and prevents concurrent distinct observations from
using stale sequence numbers.

For E145, the atomic identity is the experiment/idempotency-key tuple and the
fingerprint binds the input digest. Replays of the same tuple and input return
the original event; a different input under that tuple is rejected and must
be represented by E146. Other lifecycle events use event ID plus observation
ID as their atomic identity, with the full observation fingerprint.

Regression coverage includes concurrent duplicate E145 submissions,
concurrent distinct observations sharing one session, and replay after
reopening the SQLite store. These tests establish local SQLite behavior only;
they do not establish multi-host distributed locking, production runtime
coverage, independent reproduction, or TECT-X acceptance.
