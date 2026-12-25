# W27.38 — Half-open neutral wrapper recovery regression

## Purpose

Exercise the complete W27.31 acquisition wrapper across a half-open probe
whose outcome is neutral rather than an availability failure.

## Scenario

A deterministic clock advances an OPEN host circuit through its cooldown.
The wrapper admits one half-open probe, whose fake connection raises a
non-retryable TLS error. The wrapper must fail closed while releasing the
probe slot and retaining HALF_OPEN state. A subsequent wrapper call is then
admitted; a successful HTTP 200 closes the circuit.

## Validation

The test uses injected fake connections and a monotonic clock. It asserts
both wrapper outcomes, the intermediate HALF_OPEN state, final CLOSED state,
and exactly one invocation of each transport factory.

## Limitations

This is process-local state-machine and wrapper integration testing. It does
not validate real TLS/certificate behavior, network conditions, distributed
coordination, durable state, source identity, evidence authenticity, or
scientific truth.
