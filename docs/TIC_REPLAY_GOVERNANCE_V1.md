# TIC governed replay, backend registry and retention v1

Schema: `imia.tic-replay-governance.v1`.

## Components

- Dataset retention delegates to the existing `millennium_artifact_store`
  content-addressed SHA-256 store. The artifact manifest retains the caller's
  source URL and immutable source revision. It does not fetch or authenticate
  the source.
- `TICBackendRegistry` records immutable-by-ID backend descriptors: name,
  version, runtime, platform, dependency-lock digest, and an executable or
  container-image digest. Registration is in-memory and duplicate IDs fail.
- `run_governed_tic_replay` verifies the retained dataset, resolves the backend,
  checks its name/version against the finding, invokes W3.6 replay, and appends
  an audit record binding finding, artifact, configuration, backend descriptor,
  timestamps, and outcome.
- `TICReplayAuditLedger` appends unique replay IDs to a SHA-256-linked sequence
  and can verify its current in-memory chain.

## Assurance boundaries

A stored artifact's digest establishes byte-integrity agreement only. A backend
descriptor records declared environment metadata; it does not authenticate the
executable, container, dependency installation, operator, or runtime. The runner
is still caller-supplied. The ledger is in-memory; durable export, access control,
concurrent-writer coordination, signatures, and trusted timestamping are not
implemented here. A hash chain detects accidental or unsophisticated edits only
when a trusted prior head is retained independently; it is not tamper-proof.

A `REPRODUCED` replay remains computational replay under supplied inputs and
declared identity. It does not establish scientific truth, independent
replication, theorem correctness, or formal proof validity.
