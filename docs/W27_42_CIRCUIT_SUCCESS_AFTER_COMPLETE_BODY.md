# W27.42 — Circuit-breaker success requires complete response body

## Purpose

A successful HTTP status line is not sufficient to establish that the evidence transport completed. The transport streams and validates the response body after receiving headers. This regression aligns the circuit-breaker success signal with that complete transfer boundary.

## Behavior

- HTTP 200 does not close a half-open circuit immediately.
- The response wrapper records success only after body reads reach EOF.
- Retryable body-read failures count as availability failures and reopen a half-open circuit.
- Non-retryable body-read failures release the probe neutrally.
- If the caller stops reading before EOF (for example, a byte-limit rejection), connection close releases the probe neutrally.
- Existing response status classification remains: retryable HTTP statuses count as failures; other non-200 statuses are neutral.

## Validation

Deterministic fake connection/response and injected monotonic clock. Tests cover retryable body timeout during half-open recovery and successful EOF recovery. No live network I/O.

## Assurance limits

This is process-local wrapper behavior under simulated response streams. It does not establish real network behavior, distributed coordination, durable state, source identity, evidence authenticity, evidence relevance, or scientific truth.
