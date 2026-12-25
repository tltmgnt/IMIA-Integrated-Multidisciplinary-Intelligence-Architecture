# W27.35 — Wrapper-level stale outcome regression

## Purpose

Exercise W27.34 generation fencing through the real evidence-acquisition
wrapper, rather than only calling the breaker state machine directly.

## Scenario

A request is admitted while the breaker is CLOSED and pauses before returning
its HTTP response. A newer retryable failure opens the breaker and advances
the host generation. The older request then returns HTTP 200. The wrapper
must preserve the newer OPEN state because the success belongs to an obsolete
generation.

## Validation

The deterministic test uses events and a fake connection; it performs no
live network I/O. It asserts that the acquisition completes, its response is
accepted by the acquisition layer, and the breaker remains OPEN after the
stale success.

## Limitations

This is an in-process concurrency regression with a fake transport. It does
not establish distributed coordination, durable state, real-network behavior,
source identity, evidence authenticity, measurement validity, or scientific
truth.
