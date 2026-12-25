# W27.29 — Cancellable per-host governance waits

## Purpose

Close the W27.28 cooperative-cancellation gap while a request is queued for a
per-host concurrency slot or waiting for the host's minimum start interval.
Cancellation should not remain pending until the entire semaphore/rate wait
finishes.

## Implementation

HostRequestGovernor.acquire_slot now uses bounded timed semaphore acquisition
and polls the supplied control callback between waits.
HostRequestGovernor.before_attempt polls during the minimum-interval wait in
short slices. The retry facade passes its existing cancellation/deadline
checkpoint into both operations. The default governor also receives the retry
sleep function, so W27.28's deadline-aware sleep path is reused for rate waits.

A stop signal raises the existing internal AcquisitionInterrupted exception.
If cancellation or a callback exception occurs immediately after a semaphore
slot is acquired, the slot is released before propagating the exception.
The attempt budget is reserved before a rate wait; a cancelled reservation
therefore still consumes one configured host attempt, but it does not create a
connection or increment W27.28's observed network-attempt telemetry.

## Validation

Deterministic tests cover cancellation while queued behind a held semaphore,
callback exceptions without semaphore leaks, cancellation during a rate-limit
wait, and a stop signal at the final checkpoint. Tests use short polling
intervals and injected clocks/sleep functions where appropriate.

## Limits

This is cooperative cancellation, not thread preemption. Detection latency
while queued is bounded by the configured polling interval plus scheduler
delay. It does not interrupt a socket connect/read already in progress, a
blocking custom callback, or process termination. The host governor remains
process-local and is not a distributed rate/concurrency limiter. No claim is
made about source authenticity, evidentiary relevance, operational
independence, or scientific truth.
