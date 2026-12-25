# W27.32 — Concurrent circuit-breaker assurance

## Purpose

W27.32 adds contention-focused regression tests for the W27.31 process-local per-host circuit breaker. It does not change runtime policy or claim distributed coordination.

## Tests

- **Simultaneous half-open admission:** 24 threads contend at a barrier after cooldown. Exactly one must acquire the probe; all others must be rejected.
- **Per-host isolation:** an open circuit for one host must not block a different host.
- **Cooldown boundary:** a probe is admissible when monotonic time reaches the configured deadline.
- **Concurrent observation:** snapshots remain structurally valid while another thread performs state transitions.

## Assurance boundary

These tests exercise in-process thread contention and state visibility. They do not establish correctness across processes, machines, restarts, or distributed deployments. They do not test real network concurrency, source identity, DNS authenticity, evidence relevance, operational independence, or scientific truth. The breaker remains an availability-control mechanism.

## Acceptance

All four tests pass deterministically; no live network is used. Existing W27.31 tests and the repository's required exact-head CI must also pass before merge.
