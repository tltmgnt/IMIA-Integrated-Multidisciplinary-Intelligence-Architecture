# W27.22 — Governed evidence acquisition and verification pipeline

## Purpose

W27.22 composes W27.21 acquisition-receipt policy validation with W27.20 signed-artifact content verification. It provides one deterministic acceptance boundary from caller-supplied acquisition receipts to W27.19 signature-accepted evidence references.

## Acceptance sequence

1. W27.21 validates every acquisition record: exact HTTPS host allow-list, no redirects, status/TLS assertions, content-type allow-list, byte length, maximum size, SHA-256 integrity, and unique reference.
2. If any acquisition record fails, the pipeline stops and does not call W27.20.
3. W27.20 verifies Ed25519 attestations and checks artifact bytes against the digest bound by each accepted W27.19 attestation.
4. The pipeline requires exact set equality between acquired references and signed references. Missing or unreferenced extra artifacts fail closed.
5. The public result reports counts, rejected records and reference discrepancies, but never returns evidence bytes.

## Security boundary

No network, DNS, TLS, filesystem, or URL access is performed. The caller supplies both receipt fields and bytes; `tls_verified` and `acquired_at` remain assertions. The pipeline does not authenticate source servers, reviewer identities, operational domains, trusted time, or evidence relevance, and it does not establish scientific truth. A successful result means only that the supplied batch met the declared receipt policy and its bytes matched the signed evidence digests.

## Validation

Tests cover successful composition, acquisition-policy rejection, a receipt digest that differs from the signed digest, unreferenced extra artifacts, missing signed references, and invalid attestation signatures.
