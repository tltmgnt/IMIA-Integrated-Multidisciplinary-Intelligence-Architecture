# W27.25 — Aggregate-bounded governed evidence acquisition

## Purpose
W27.25 composes the W27.24 pinned HTTPS transport with W27.22 signed evidence verification and introduces explicit batch-level resource limits.

## Resource controls
- Maximum request count is checked before any network activity.
- W27.24 enforces a per-artifact streaming byte ceiling.
- W27.24 additionally enforces an aggregate batch byte ceiling while streaming, before appending bytes beyond the configured budget.
- Each connection has a finite timeout; reads are incremental and content length is checked when supplied.
- Any transport failure rejects the complete batch and clears artifact records and audit output.
- No partial batch is submitted to W27.22.

## Governed composition
On successful acquisition, the wrapper passes the in-memory acquisition records directly to W27.22. W27.22 validates receipt policy, signed attestations and exact evidence-reference coverage. The wrapper returns only verification metadata and the transport's metadata-only audit summary; artifact bytes are not returned.

## Tests
Tests verify request-count rejection before transport, aggregate-budget propagation, W27.22 composition, no verifier call after transport rejection, and absence of artifact bytes in the public result. W27.24 transport tests cover streaming enforcement.

## Assurance limits
Caller-supplied DNS answers remain unauthenticated. TLS validates the requested hostname but does not establish organizational identity. Local time is untrusted. This layer does not prove source identity, reviewer identity, operational independence, evidentiary relevance or scientific truth. It does not provide process-level isolation, an OS sandbox, persistent artifact storage, trusted timestamping, or global egress policy.


## W27.26 — Aggregate accounting regression correction

The W27.25 transport initialized and checked a cumulative byte budget but did not increment the committed aggregate counter after an artifact passed all checks. This could leave the public aggregate count at zero and allow later artifacts to be checked against an incorrect remaining budget. W27.26 commits each artifact's byte count only after its complete response passes per-artifact and Content-Length validation. A failed batch still returns no artifact records or audit entries. Regression tests cover cumulative accounting and rejection when a later artifact would exceed the aggregate ceiling.

This correction does not add retry behavior or cross-process concurrency enforcement. Those remain separate controls and must not be inferred from this fix.
