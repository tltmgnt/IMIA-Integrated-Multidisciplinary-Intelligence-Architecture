# FI-028 — Independent-process reproduction of hosted anchor behavior

## Objective

Reproduce FI-025 host-anchor persistence and compare-and-swap behavior from
separate Python processes rather than relying only on multiple objects in one
test process.

## Reproduction cases

1. Two independent processes race to advance the same root from the empty
   head. Exactly one compare-and-swap may succeed; both processes must observe
   the same committed head.
2. A newly started process opens an existing anchor database and must observe
   the persisted head, rejecting a stale predecessor.

## Evidence boundary

These tests exercise separate processes against the same SQLite adapter and
filesystem. They are not an independently authored implementation, an
independent organization reproduction, a multi-host test, or a proof against
a privileged administrator restoring the database. The result is
cross-process regression evidence only.
