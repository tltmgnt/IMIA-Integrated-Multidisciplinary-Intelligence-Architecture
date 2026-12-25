# W27.24 — Pinned HTTPS evidence transport

## Purpose
W27.24 implements bounded transport after W27.23 destination authorization. The default HTTPS connection dials an authorized IP literal directly while retaining the original URL hostname for TLS SNI and certificate hostname validation.

## Request and connection contract
Each request supplies an evidence reference, HTTPS URL and caller-supplied DNS answer set. W27.23 authorizes the complete set before a socket opens. No DNS lookup is performed. The transport connects directly to a selected IP literal, sends the original hostname in the HTTP Host header, uses the default certificate-verifying SSL context and does not use proxy or CONNECT tunneling behavior.

## Response policy
- GET only; HTTPS port 443 only.
- Redirects are never followed; only status 200 is accepted.
- Content type must match the configured allow-list.
- Content-Length is checked before reading when present.
- The body is read incrementally and rejected immediately after crossing the byte limit.
- Declared length must equal streamed length.
- SHA-256 is computed over the received bytes.
- Batch acceptance is atomic; any failure clears all returned acquisition records.
- Audit summary includes host, pinned IP, TLS hostname, status, media type, byte count, digest and explicitly untrusted local-clock timestamp; no artifact bytes.

## Composition
A successful acquisition_records collection can be passed to W27.22. It contains bytes needed for signed digest verification. The separate audit_summary is metadata-only. Do not persist raw artifact bytes in logs.

## Test boundary
Tests inject a fake connection factory and do not open sockets. The production default uses http.client.HTTPSConnection, socket.create_connection to the pinned literal, and ssl.create_default_context with the original hostname as server_hostname.

## Assurance limits
DNS answers are caller-supplied and unauthenticated; DNSSEC is not checked and callers can lie about answers. TLS validates the certificate for the requested hostname, not the organization behind it. Local acquisition time is not trusted time. The adapter does not establish source identity, evidence relevance, operational independence or scientific truth. This is not a sandbox or substitute for OS-level egress policy; production deployment still needs process/container network restrictions, resource quotas and monitoring.
