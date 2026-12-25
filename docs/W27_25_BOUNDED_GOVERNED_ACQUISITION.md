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
