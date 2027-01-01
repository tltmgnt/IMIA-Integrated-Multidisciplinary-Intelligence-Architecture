# TGA-Ω M2.6 — Signed authorization binding

## Scope

M2.6 adds a signed, digest-bound human decision over one exact M2.2
transformation plan and one exact M2.5 static dry-run report. The signature
covers the authorization ID, purpose, plan digest, dry-run digest, decision,
approver name, issue time, and expiry. Verification checks the enrolled
Ed25519 key, fingerprint, reviewer name, active status, validity interval,
revocation policy, and signature.

## Interface

- `authorization_signing_payload(...)` produces domain-separated canonical
  bytes for the approver to sign with their private key.
- `create_tga_authorization_receipt(...)` validates the plan and dry-run,
  verifies the signature and registry policy, and emits a receipt.
- `validate_tga_authorization_receipt(...)` recomputes all bindings and
  re-verifies the signature and key policy at a caller-supplied UTC instant.

Decisions are `APPROVE_PLAN` and `REJECT_PLAN`. Receipts are bound to both
`plan_digest` and `simulation_digest`; substitution of either invalidates
the receipt. Receipts expire and are rejected after expiry or effective key
revocation.

## Assurance boundaries

An approved receipt means an enrolled private key signed approval of the
exact plan and dry-run payload. It does not independently establish the
reviewer's real-world identity, expertise, independence, conflict status, or
the correctness/safety of the plan. The production trusted-reviewer registry
is currently empty, so no production authorization can be issued until
legitimate reviewers are enrolled through a separate human-governed process.

Crucially, approval is not permission to execute. Every receipt retains
`execution=NOT_AUTHORIZED`, `independent_verification=NOT_PERFORMED`,
`tect_x_decision=NOT_ISSUED`, and `gap_closure=NOT_AUTHORIZED`. The supplied
verification time is caller context, not a trusted timestamp. No append-only
audit log, trusted time service, key enrollment workflow, execution runner,
or TECT-X state transition is introduced in M2.6.

## Tests

The focused tests cover valid approval, signed rejection, exact plan/dry-run
binding, signature tampering, unknown keys, expiry, revocation, unknown fields,
and attempted authority escalation.
