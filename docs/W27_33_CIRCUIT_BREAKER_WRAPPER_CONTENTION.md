# W27.33 — Circuit-breaker wrapper contention assurance

## Purpose

W27.33 tests the integrated acquisition wrapper under concurrent contention,
rather than testing only the breaker state machine in isolation. It holds one
half-open probe inside the injected connection factory while competing
callers exercise the same shared breaker instance.

## Scenario and acceptance

- Seed one host breaker into OPEN, advance the injected monotonic clock to the
  cooldown boundary, and start 12 acquisition calls behind a thread barrier.
- Hold the admitted half-open caller before it can create its connection.
- Require all 11 competing callers to finish fail-closed while the probe is
  still held.
- Release the probe with an HTTP 200 response.
- Assert exactly one connection-factory invocation, exactly one accepted
  acquisition, 11 rejected acquisitions, no worker exceptions, and a final
  CLOSED breaker state.

The test uses an injected fake connection and performs no live network I/O.
It validates wrapper-level single-probe admission in one process; it does not
establish distributed coordination, restart durability, or real-network
behavior.

## Assurance boundary

This is an availability-control regression test. It does not authenticate the
source, DNS answers, reviewer, organization, or evidence; it does not establish
evidence relevance, operational independence, trusted time, or scientific
truth. Existing W27.23 pinning, W27.24 transport policy, W27.27 retry limits,
W27.28 cancellation, W27.30 Retry-After handling, and W27.31 breaker policy
remain unchanged.
