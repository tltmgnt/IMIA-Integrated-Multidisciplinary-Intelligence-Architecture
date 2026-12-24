# W3.17 — Persistent Campaign Memory v1

Schema: `imia.campaign-store.v1`

## Purpose

W3.17 adds durable, versioned SQLite snapshots for the W3.16 campaign state.
It allows a caller to save a campaign snapshot, retrieve the latest or a
specific revision, inspect revision history, and detect accidental payload
corruption before returning data.

## API

`CampaignStore(database)` provides:

- `save(campaign, expected_version=None)`: append a snapshot. A campaign
  object may expose `to_dict()`; a JSON-compatible dictionary is also accepted.
  `expected_version=0` is create-only; a positive value is optimistic
  concurrency control against the current latest version.
- `load(campaign_id, version=None)`: retrieve and verify latest or specified
  revision.
- `history(campaign_id)`: retrieve all verified revisions in version order.
- `list_campaigns()`: list campaign IDs and latest revision metadata.

Each revision is immutable through this API. A save creates a new revision;
it never updates an earlier snapshot. SQLite transactions serialize competing
writers, and expected-version checks reject stale updates. Each operation closes
its short-lived connection; shared in-memory stores retain one explicit anchor
connection until close() or context-manager exit.

## Integrity and security boundary

The canonical JSON payload is SHA-256 hashed and checked on every load.
This detects accidental corruption or mismatched payloads. It does not provide
authenticity against an attacker who can alter both the payload and digest,
nor does it make the database tamper-proof. Protect the database and backups
with operating-system access controls and independent backup procedures.

## Resume semantics and limitations

The store returns a verified JSON snapshot; it does not silently reconstruct
live Python objects, resume a RUNNING experiment, or rerun external work.
A caller must validate the snapshot schema and explicitly rehydrate supported
W3.16 objects. Existing W3.16 serialization is a campaign snapshot contract;
future schema migrations must be explicit. This milestone does not add
multi-process orchestration, distributed locking, encryption, authentication,
or automatic knowledge promotion.

## Validation

Thirteen regression tests cover save/load, revision history, stale-writer
rejection, automatic version increment, malformed payloads, missing records,
digest mismatch, campaign listing, in-memory SQLite behavior and per-instance isolation, invalid version
preconditions and connection lifecycle. Passing
status requires executing the tests and checking repository CI on this PR.
