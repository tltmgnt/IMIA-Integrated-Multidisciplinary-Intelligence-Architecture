# W27.23 — DNS destination safety preflight

## Purpose

W27.23 adds a deterministic SSRF destination gate for the next evidence-acquisition transport adapter. It accepts a URL, the configured hostname allow-list, and an explicit caller-supplied DNS answer set. It rejects the entire answer set unless every address is a unique globally routable IP literal.

## Policy

- HTTPS only; default/443 port only.
- Exact normalized hostname membership in the allow-list.
- Reject URL credentials and fragments.
- Require a non-empty DNS answer set within a configurable maximum.
- Parse every answer as an IP literal and require `ipaddress.ip_address(...).is_global`.
- Reject loopback, private, link-local, multicast, unspecified, reserved, documentation, and other non-global/special-purpose ranges.
- Reject duplicate canonical addresses and mixed public/non-public answer sets.
- Return canonical, deterministic pinned addresses only on complete acceptance.

## Transport contract

A future transport must connect directly to one of the returned pinned IP addresses and must not perform a second hostname resolution between policy approval and connection. It must preserve the original hostname for TLS SNI and certificate hostname validation. It must separately enforce response streaming limits, redirect prohibition, content-type policy, status policy, and digest verification before passing bytes to W27.21/W27.22.

## Assurance limits

This module does not resolve DNS, open sockets, download content, verify DNSSEC, prove the supplied answers came from a resolver, prevent a caller from lying about answers, or enforce that a downstream transport obeys the pin. A compliant transport must enforce IP pinning at connection time; otherwise DNS rebinding/TOCTOU risk remains. `is_global` is a library classification, not a guarantee of reachability or safety of a remote service. TLS, source identity, acquisition time, evidentiary relevance, operational independence, and scientific truth are not established.

## Tests

Adversarial tests cover private and special-purpose IPv4/IPv6 ranges, mixed answer sets, malformed/empty/duplicate answers, host/URL bypasses, maximum answer limits, and explicit no-network assertions.
