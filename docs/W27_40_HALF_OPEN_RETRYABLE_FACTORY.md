# W27.40 — Half-open retryable connection-factory failure regression

## Purpose

Verify the complete acquisition wrapper reopens a half-open host circuit when
connection construction itself fails with a retryable transport exception.

## Scenario

A deterministic clock advances an OPEN circuit through its cooldown. The
wrapper admits a half-open probe, but the injected connection factory raises
a retryable socket timeout before returning a connection. The wrapper must
fail closed, count the transport failure, reopen the circuit for a fresh
cooldown, and prevent retry attempts from reaching the factory while OPEN.

## Validation

The test uses an injected monotonic clock and fake factory. It asserts the
failed acquisition, OPEN state, full renewed cooldown, and exactly one
factory invocation despite a three-attempt acquisition policy.

## Limitations

This is deterministic process-local wrapper testing. It does not validate
real socket behavior, network conditions, distributed coordination, durable
state, source identity, evidence authenticity, or scientific truth.
