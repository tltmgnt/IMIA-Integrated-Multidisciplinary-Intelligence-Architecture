# FI-030 — N-way host-anchor compare-and-swap contention

## Objective

Extend FI-028's two-process compare-and-swap race test to a synchronized
eight-process contention test against one shared FI-025 SQLite anchor.

## Test design

Eight independent Python processes wait behind a shared release barrier, then
attempt to advance the same root from sequence zero using distinct successor
digests. The test requires exactly one successful compare-and-swap, and every
worker must observe the same committed sequence-one head. A sequential
multi-step progression test checks that valid one-step advances remain usable.

## Assurance boundary

This is bounded same-host process contention against the same SQLite adapter.
It is not a multi-host or distributed consensus test, does not prove fairness
or starvation freedom, and does not protect against privileged database
replacement or rollback. It is not an independent implementation or formal
proof.
