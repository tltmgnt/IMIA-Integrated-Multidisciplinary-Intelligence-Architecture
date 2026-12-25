# W27.6 — Remote Authenticated Trust-Anchor API and Recovery Reconciliation

## Scope

W27.6 exposes the W27.5 anchor through a JSON WSGI API and an HTTPS-only client. The API supports signed-head reads and signed compare-and-swap updates. The client verifies service signatures, root scoping, sequence/digest shape, request IDs, and receipts. A pure reconciliation classifier labels local/remote state without mutating either database.

## Endpoints

- `GET /v1/head/{root_fingerprint}`: returns a service-Ed25519-signed head. Genesis is sequence 0 with null snapshot and receipt digests.
- `POST /v1/compare-and-swap`: accepts a W27.5 Ed25519-signed request and returns the signed W27.5 receipt. Stale/forked heads return HTTP 409.
- JSON request/response bodies are bounded to 64 KiB. Responses set `Cache-Control: no-store`.

## Client security

The client rejects non-HTTPS base URLs, embedded credentials, query/fragment components, and redirects. Its default urllib opener uses the platform certificate store and a default TLS-verifying SSL context. It verifies signed heads and receipts against a configured Ed25519 service public key. Applications must provision that key through a trusted channel and pin/rotate it under a separate governance procedure.

The WSGI application is transport-agnostic and does not terminate TLS. Production deployment MUST place it behind a separately administered TLS terminator with certificate lifecycle management, access controls, rate limiting, monitoring, and protected network boundaries. Request signatures authorize update content; TLS protects transport. Neither authenticates a human identity or proves the organization behind a key. The injected opener option exists for tests; production must use the default verified HTTPS opener.

## Crash/recovery protocol

The client/service does not silently mutate W27.4 state. Use this explicit sequence:

1. Query the signed remote head and verify its signature/root fingerprint.
2. Read the local W27.4 head and compare sequence plus digest.
3. If equal, proceed.
4. If remote is exactly one ahead, fetch/recover the corresponding root-signed W27.3 snapshot, verify its signature, predecessor, validity interval and digest, then require operator-approved reconciliation into W27.4 using the verified remote pin.
5. If local is exactly one ahead, treat it as an ambiguous prior anchor update. Retry the identical W27.5 request ID to obtain the original receipt, then verify the remote head; do not create a new request or accept another policy.
6. If the gap exceeds one or digests conflict at equal sequence, fail closed and investigate. Never reset either side automatically.
7. Retain the verified signed receipt and external pin in a separately protected backup domain.

The pure `classify_anchor_reconciliation` function reports SYNCHRONIZED, REMOTE_AHEAD_ONE, LOCAL_AHEAD_ONE, or DIVERGED. It never performs recovery or writes state.

## Validation

Tests cover signed genesis-head verification, WSGI route behavior, bounded malformed requests, signed CAS response, HTTPS-only client configuration, and all reconciliation states. Network/TLS interoperability, certificate rotation, proxy policy, production identity management, remote backup and crash-injection drills remain deployment acceptance tests.

## Progress block

- Output ID: W27.6
- Title: Remote authenticated trust-anchor API and recovery reconciliation
- Implementation: IMPLEMENTED (WSGI reference API, HTTPS client, pure recovery classifier)
- Validation: PENDING exact-head CI
- Evidence: `src/imia/w27_6_remote_anchor.py`, `tests/test_w27_6_remote_anchor.py`, this document
- Results: No deployed independent service, trusted time, human identity authentication, or operational recovery drill claimed.
- Limitations: WSGI API requires separately operated TLS termination; service key provisioning is external.
- Risks/blockers: Production deployment, TLS/certificate lifecycle, network policy, key rotation, remote backup, and crash-injection drills remain outstanding.
- Next action: Pass exact-head CI, then run external deployment and crash/recovery acceptance tests.
- Owner: IMIA maintainers
- Last updated: 2026-12-25


## W27.6.1 receipt-binding hardening

A follow-up hardening change closes a response-binding gap in the initial client:
- Every security-relevant signed receipt field is compared with the submitted request.
- The receipt's `request_payload_sha256` must equal SHA-256 over the canonical bytes of the exact request mapping sent by the client.
- Root fingerprints are validated as lowercase SHA-256 before they are used in a request path.
- Adversarial tests construct correctly signed but mismatched receipts, proving that signature validity does not bypass request binding.

This is protocol-integrity validation, not proof that the remote service is independently administered, that its key belongs to a named organization, or that the underlying policy/measurement is scientifically correct.
