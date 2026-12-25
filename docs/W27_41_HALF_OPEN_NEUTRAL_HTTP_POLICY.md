# W27.41 — Half-open neutral HTTP policy outcome

## Purpose

Exercise the complete evidence-acquisition wrapper when a half-open probe receives a non-retryable HTTP status (404). The status is a resource/policy outcome, not evidence that the host is transiently unavailable.

## Expected behavior

- The acquisition fails closed; the rejected response is not accepted as evidence.
- The breaker records a neutral outcome, releases the half-open probe slot, and remains HALF_OPEN.
- The non-retryable response is not retried, even when the acquisition retry budget permits three attempts.
- A subsequent successful HTTP 200 probe can be admitted and close the breaker.

## Validation scope

Deterministic fake connection, fake response, and injected monotonic clock. No live network I/O or runtime behavior change.

## Assurance limits

This regression establishes wrapper behavior for the simulated 404 path only. It does not establish real server behavior, DNS authenticity, TLS identity, distributed coordination, durable breaker state, evidence relevance, source authenticity, or scientific truth.
