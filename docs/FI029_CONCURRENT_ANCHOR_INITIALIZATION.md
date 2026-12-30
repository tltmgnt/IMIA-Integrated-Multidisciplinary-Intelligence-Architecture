# FI-029 — Concurrent first-use initialization and anchor integrity

## Objective

Close and regression-test a first-use race in the FI-025 SQLite host anchor.
Previously, separate processes could both observe an absent schema marker and
attempt to insert it, while the constructor also had an unhandled race when
creating the database file.

## Implementation

- Database-file creation tolerates a concurrent creator, then rechecks that
  the resulting path is a regular non-symlink file.
- Schema creation and marker validation execute inside one
  `BEGIN IMMEDIATE` transaction, serializing first-use initialization.
- Schema incompatibility and malformed persisted heads fail closed.

## Verification scope

The targeted tests synchronize two independent processes before constructing
the same previously absent database. Additional tests cover root isolation,
an incompatible schema marker, and malformed persisted state.

## Assurance boundary

This is same-host SQLite initialization and corruption-detection evidence.
It does not establish multi-host coordination, protection against privileged
database replacement or rollback, hardware-backed monotonicity, or production
acceptance. Filesystem race resistance beyond the tested same-host scenario is
not claimed.
