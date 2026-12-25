# W27.28 — Cancellation, Deadlines, and Retry Telemetry

## Contract

W27.28 composes the W27.27 bounded retry/host governor with cooperative
cancellation and an absolute monotonic deadline. Use
`acquire_evidence_batch_with_deadline`; pass `deadline_monotonic` in the
clock domain of the injected `monotonic` function.

Checks occur before each artifact/pin, before retry attempts, during bounded
backoff (in short sleep slices), and between streamed response chunks. A
cancellation, expired deadline, or cancellation-callback error rejects the
whole batch and returns no acquisition records or artifact audit rows.

## Telemetry

The metadata-only `retry_telemetry` includes per-host attempt counts,
retryable HTTP status counts, retryable transport exception counts, measured
backoff and elapsed seconds, and cancellation/deadline flags. It excludes
artifact bytes, URL paths and query strings, and request headers. Hostnames
are included as aggregation keys.

## Resource and interruption limits

Cancellation is cooperative, not a hard interrupt. It is checked between
blocking operations; it cannot interrupt an in-progress socket connect or
response.read call. Configure finite socket timeouts. Hard interruption of
blocked I/O requires transport-level socket cancellation or an independently
managed cancellable transport. W27.29 adds timed semaphore acquisition and short-slice polling during
per-host rate waits, so cooperative cancellation is now observed while queued
for those governance controls. This remains polling rather than thread
preemption. The deadline still cannot bound worst-case wall-clock completion
under a blocked socket or a blocking custom callback.

The deadline uses a monotonic clock and is not a trusted timestamp. The
per-host governor remains process-local. Existing exact IP pinning, original
hostname TLS validation, redirect prohibition, retry classification, per-
artifact and aggregate byte limits, and batch atomicity remain in force.

## Validation

Deterministic tests cover cancellation before network access, deadline expiry,
cancellation during response streaming and retry backoff, callback failure,
batch atomicity, and metadata-only telemetry. These are software tests, not
proof of remote-source authenticity, evidence relevance, operational
independence, or scientific truth.
