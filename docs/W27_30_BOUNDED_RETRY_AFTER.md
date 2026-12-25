# W27.30 — Bounded numeric Retry-After handling

## Purpose

Respect a server's numeric Retry-After delay without allowing remote response
headers to create unbounded sleeps or bypass W27.28 cancellation/deadline
checks.

## Behavior

For retryable HTTP responses, the retry facade reads Retry-After case
insensitively. A finite, non-negative numeric delta-seconds value is honored
when it is no greater than the configured maximum backoff. The actual delay is
the greater of the bounded exponential backoff and the numeric server hint.

If a valid numeric hint exceeds the configured maximum, the response is
returned to W27.24 for normal policy rejection; the client does not retry
earlier than the server's requested delay. Missing, malformed, negative,
non-finite, and HTTP-date values are ignored and the bounded exponential
backoff remains in effect. HTTP-date parsing is deliberately unsupported to
avoid introducing wall-clock dependence.

The existing injected sleep path is retained, so W27.28 cancellation and
monotonic-deadline checkpoints remain active during the selected delay.

## Validation

Tests cover a numeric hint within the cap, a hint above the cap (no early
retry), and an HTTP-date hint falling back to exponential backoff. Existing
retry tests continue to exercise pin reuse, retry classification, and
fail-closed behavior.

## Limits

This is a bounded client policy, not a guarantee of exact server scheduling.
The cap can cause a retryable response to be rejected rather than retried.
HTTP-date Retry-After values are not interpreted. Retry-After is untrusted
remote input and does not establish source identity, evidence authenticity,
evidentiary relevance, or scientific truth.
