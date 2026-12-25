# W27.31 — Per-host circuit breaker

## Purpose

Prevent repeated requests to an unhealthy evidence host after bounded retries
have already exhausted their transient-failure budget. W27.31 composes with
W27.27 retry classification and W27.30 Retry-After handling; it does not
replace either policy.

## State machine

- **CLOSED:** requests proceed; consecutive retryable transport failures and
  HTTP 429/500/502/503/504 responses increment the host failure count.
- **OPEN:** once the configured threshold is reached, requests fail closed
  without network activity until the monotonic cooldown expires.
- **HALF_OPEN:** after cooldown, exactly one caller may perform a probe. A
  successful HTTP 200 closes and resets the breaker. A retryable failure
  reopens it for another cooldown. A non-availability outcome releases the
  probe without counting as success or failure.

The breaker is keyed by normalized host, shared only when callers reuse the
same breaker instance, and uses an injected monotonic clock for deterministic
tests. Each admitted attempt carries a generation token. Opening or closing a
circuit advances the generation; late outcomes from an earlier generation are
ignored, so an in-flight request that began before OPEN cannot close the newer
circuit or extend its cooldown. It does not sleep while open.

## Safety and composition

The wrapper leaves W27.23 destination authorization, W27.24 exact IP pinning,
TLS hostname verification, redirect prohibition, response limits, batch
atomicity, W27.27 retry limits, W27.28 cooperative cancellation, and W27.30
numeric Retry-After handling in place. Circuit-open errors are rejected by the
existing fail-closed transport path. The breaker never selects a new address
or bypasses a pin.

## Validation

Tests cover threshold opening, no-network rejection while open, one half-open
probe, successful close/reset, failure-driven reopen, neutral probe release,
and stale in-flight success/failure outcomes after a newer OPEN transition.

## Limitations

This is process-local, in-memory availability control, not distributed
coordination or a durable outage record. It is not a security reputation
system: TLS failures, redirects, content-policy failures, and other neutral
outcomes do not count as host availability failures. A circuit state does not
establish source identity, evidence authenticity, relevance, operational
independence, or scientific truth.
