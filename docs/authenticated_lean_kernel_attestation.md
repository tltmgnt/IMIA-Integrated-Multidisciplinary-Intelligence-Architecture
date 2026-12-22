# Milestone 156 — Authenticated Lean Runner and Kernel-Result Attestation

## Objective

Add a cryptographically authenticated, statement-bound attestation layer to
execution evidence. The verifier supplies a trust-key map; shared secrets are
never persisted in the registry.

## Attestation fields

Each signed payload binds:
- attestation ID, key ID, runner ID and runner profile;
- candidate and problem identity;
- exact registered statement ID/version and statement SHA-256;
- formal source SHA-256 and preceding execution-result SHA-256;
- Lean version, kernel version, kernel binary SHA-256 and project manifest SHA-256;
- kernel outcome, kernel return code, UTC issue time and one-time nonce.

## Verification flow

1. Validate the registered statement version and execution evidence digest.
2. Verify the HMAC-SHA256 signature using the verifier's trusted key for key ID.
3. Compare every identity, source, statement, runner and execution field to the
   registered statement and candidate-specific execution record.
4. Classify authenticated kernel acceptance, rejection, or error.
5. Append authenticated, correctly bound attestations to a replay-resistant,
   append-only registry.

## Status semantics

- `AUTHENTICATED_KERNEL_ACCEPTED`: trusted shared-key holder attested a successful
  kernel outcome for the exact registered execution.
- `AUTHENTICATED_KERNEL_REJECTED`: authenticated negative kernel result.
- `AUTHENTICATED_KERNEL_ERROR`: authenticated kernel error.
- `BINDING_MISMATCH`: signature may be valid, but payload does not bind to the
  exact statement or execution.
- `UNAUTHENTICATED`: unknown key or invalid signature.

## Security boundary

HMAC authenticates possession of a shared secret, not a human identity. Every
trusted runner/verifier sharing the key can create attestations; protect, rotate,
and scope keys outside this module. This implementation does not provision
hardware roots of trust, manage secrets, verify TLS, attest a container/host,
independently inspect Lean logs, parse proof terms, or re-run the kernel. Kernel
binary and project-manifest digests are signed assertions, not independently
measured facts. A signed `KERNEL_ACCEPTED` is authenticated runner testimony,
not by itself an independently verified mathematical proof. The system keeps
`proof_validity=NOT_VERIFIED` and never mutates claim status.

Tests use synthetic statements and test-only shared secrets.
