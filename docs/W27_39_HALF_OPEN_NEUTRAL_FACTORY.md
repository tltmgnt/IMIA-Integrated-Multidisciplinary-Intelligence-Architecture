# W27.39 — Half-open neutral connection-factory recovery regression

## Purpose

Cover the neutral exception path raised while the guarded connection factory
constructs a connection for a half-open probe.

## Scenario

A deterministic clock advances an OPEN host circuit through its cooldown.
The acquisition wrapper admits a half-open probe, but the injected factory
raises a non-retryable `ValueError` before returning a connection. The
wrapper must fail closed, release the probe slot, and retain HALF_OPEN state.
A subsequent wrapper call must be admitted and a successful HTTP 200 must
close the circuit.

## Validation

The test uses a fake factory, fake successful connection, and injected
monotonic clock. It checks both wrapper outcomes, the intermediate HALF_OPEN
state, final CLOSED state, and exactly one invocation of each factory.

## Limitations

This is process-local state-machine and wrapper integration testing. It does
not validate real connection establishment, network conditions, distributed
coordination, durable state, source identity, evidence authenticity, or
scientific truth.
