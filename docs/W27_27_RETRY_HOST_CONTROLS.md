# W27.27 — Bounded Retry and Per-Host Request Governance

## Purpose

Compose the W27.24 pinned HTTPS transport with a narrowly scoped retry policy and a reusable per-host request governor. The wrapper does not resolve DNS. Every retry uses the same hostname and exact authorized IP pin supplied by W27.24.

## Retry contract

- Only idempotent GET requests are accepted by the retry facade.
- Retry only connection timeout/reset/abort/broken-pipe failures and HTTP 429, 500, 502, 503, or 504.
- TLS certificate/handshake errors, redirects, non-retryable HTTP statuses, content-type/size/framing failures, and policy rejections are not retried.
- Attempts are bounded per authorized pin. Exponential backoff is capped and its sleeper is injectable for deterministic tests. W27.30 honors numeric Retry-After delta-seconds when within the configured cap; if a numeric hint exceeds the cap, it does not retry early. HTTP-date and malformed hints are ignored.
- A retry starts a fresh connection to the same pinned IP and preserves the original hostname for TLS and Host validation.
- Failures after response headers, including response-body streaming interruptions, are not retried or failed over to another pin, avoiding partial-body splice or duplicate-byte ambiguity. HTTP policy responses and TLS failures likewise stop pin iteration.

## Per-host governance

`HostRequestGovernor` provides a per-host attempt budget, a concurrency semaphore, and a minimum interval between attempt starts. Reuse one governor instance across concurrent calls in the same process to share those controls. A fresh default governor scopes limits to one call. This is not distributed enforcement; multi-process or multi-host deployments need an external shared limiter.

## Atomicity and resource boundaries

W27.24 continues to enforce per-artifact and aggregate streaming byte ceilings and rejects the complete batch if any request fails. Retries do not trigger DNS resolution and do not relax allow-lists, TLS verification, redirect prohibition, content-type checks, or byte limits. The W27.24 aggregate budget is committed only after each complete artifact is accepted.

## Validation

Deterministic tests cover transient connection and HTTP retries, exact pin reuse, no retry on redirect/TLS failure, attempt ceilings, per-host budget exhaustion, and pre-network policy validation.

## Limitations

The governor is process-local unless the caller supplies a shared instance within that process. It does not provide distributed rate enforcement, circuit breaking, HTTP-date Retry-After parsing, durable counters, OS-level egress isolation, authenticated DNS answers, trusted timestamps, source identity, evidence relevance, operational independence, or scientific truth.
