# W27.21 — Allow-listed evidence acquisition policy gate

## Purpose

W27.21 adds a deterministic policy gate for acquisition receipts and artifact bytes. It is the next layer after W27.20's signed-reference digest verifier: callers may run their own acquisition adapter, then submit its receipt and bytes for policy evaluation.

## Enforced checks

- Exact HTTPS host allow-list (no wildcard or suffix matching).
- No URL credentials, fragments, or non-default ports.
- Requested and final URLs must be identical; redirects are rejected.
- HTTP status must be 200 and the receipt must assert successful TLS verification.
- Content type must be in the configured allow-list.
- Declared byte length must equal supplied bytes and stay within a configurable maximum.
- Supplied bytes must match a lowercase SHA-256 digest.
- Duplicate evidence references fail closed.

The accepted byte mapping can be passed to W27.20's `verify_witness_evidence_artifacts` after the caller separately binds the acquisition record to the signed evidence reference and expected digest.

## Security boundary

This is a receipt validator, not a downloader. It performs no DNS lookup, HTTP request, TLS handshake, certificate validation, filesystem access, or URL dereference. Fields such as `tls_verified` and `acquired_at` are caller-supplied assertions. Therefore the module does not authenticate the source, prove that TLS actually occurred, establish trusted time, validate organizational identity, assess evidence relevance, or establish scientific truth. Production deployments must implement acquisition in a separately reviewed, sandboxed adapter and independently protect its logs and credentials.

## Validation

Adversarial tests cover allow-list enforcement, HTTP rejection, redirects, status/TLS/content-type failures, URL credentials/fragments/ports, digest and byte-length mismatches, size limits, duplicate references, and malformed policy configuration.
