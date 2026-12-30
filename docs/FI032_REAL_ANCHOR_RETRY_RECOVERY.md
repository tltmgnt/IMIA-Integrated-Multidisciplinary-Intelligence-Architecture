# FI-032 — Exact-retry recovery with the real SQLite host anchor

## Objective

Exercise FI-024's anchor-first crash-recovery contract with the FI-025 SQLite
host anchor rather than only a fake in-memory adapter.

## Scenario

1. Generate and verify a signed first policy snapshot.
2. Advance the real SQLite host anchor through its compare-and-swap.
3. Inject a one-time interruption at the local policy-state commit boundary.
4. Confirm the external anchor is at the exact target while local policy state
   remains at the predecessor.
5. Retry the identical signed snapshot and require local state to converge to
   the already-committed external target without advancing the anchor again.

## Assurance boundary

This is an integration regression test for the real SQLite adapter and existing
acceptance orchestration. The interruption is injected in-process; it is not a
power-loss or hardware-failure experiment. It does not establish that SQLite is
independently rollback-resistant, that the host is trusted, or that an external
anchor meets production security requirements. It is not a formal proof or
independent implementation reproduction.
