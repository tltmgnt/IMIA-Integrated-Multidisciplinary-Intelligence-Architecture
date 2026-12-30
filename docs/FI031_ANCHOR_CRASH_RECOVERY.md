# FI-031 — Host-anchor crash-boundary recovery

## Objective

Exercise the SQLite host anchor at two process-termination boundaries:
termination after a database update has begun but before transaction commit,
and immediate worker exit after the adapter reports a successful committed CAS.

## Test design

- Seed a known sequence-one head.
- In a child process, begin an SQLite write transaction and update the head
  without committing. Kill the process after it signals that the uncommitted
  update is present. Reopen through the adapter and require the prior head.
- In a separate child process, perform a successful adapter CAS and exit
  immediately after the CAS returns. Reopen in a fresh process context and
  require the committed head.

## Assurance boundary

These tests exercise SQLite transaction recovery on the same host and the
existing adapter. They do not simulate power loss, storage-controller cache
loss, filesystem corruption, backup restoration, privileged rollback, or
distributed failure. They are not a durability proof, independent
implementation reproduction, or production acceptance.
