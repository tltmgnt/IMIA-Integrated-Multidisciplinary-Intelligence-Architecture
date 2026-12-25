# W27.36 — Wrapper-level stale failure regression

## Purpose

Verify W27.34 generation fencing for a late retryable HTTP failure through
the complete evidence-acquisition wrapper.

## Scenario

A request is admitted while the breaker is CLOSED and pauses before its
response returns. A newer failure opens the circuit. After part of the
cooldown elapses, the older request returns HTTP 503. Its stale failure must
not restart or extend the newer cooldown.

## Validation

A deterministic fake-transport test uses thread events and an injected
monotonic clock. It asserts that the breaker remains OPEN and that the
remaining cooldown reflects elapsed time rather than a stale reset.

## Limitations

This is in-process concurrency assurance with a fake transport. It does not
establish distributed coordination, durable state, real-network behavior,
source identity, evidence authenticity, or scientific truth.
