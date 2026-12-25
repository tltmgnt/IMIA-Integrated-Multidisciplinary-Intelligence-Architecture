# W27.37 — Wrapper-level stale neutral-outcome regression

## Purpose

Verify W27.34 generation fencing for a late non-retryable TLS failure through
the complete evidence-acquisition wrapper.

## Scenario

A request is admitted while the breaker is CLOSED and pauses before its
response returns. A newer retryable failure opens the circuit. After part of
the cooldown elapses, the older request raises a TLS error. The neutral
outcome must not release or otherwise mutate the newer OPEN generation.

## Validation

A deterministic fake-transport test uses thread events and an injected
monotonic clock. It asserts fail-closed acquisition and verifies that the
remaining cooldown reflects elapsed time rather than a stale neutral update.

## Limitations

This is in-process concurrency assurance with a fake transport. It does not
establish real TLS behavior, certificate validation correctness, distributed
coordination, durable state, source identity, evidence authenticity, or
scientific truth.
