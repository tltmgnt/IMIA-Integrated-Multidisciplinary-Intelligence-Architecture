# IMIA Milestone 212 — Hardware-Backed Runner Identity and Environment Attestation

## Objective

Add a fail-closed verification boundary for externally generated hardware/platform attestation claims and bind those claims to the exact Milestone 211 execution job, reproduction package, execution receipt, runner, environment, and pinned profile.

## Implementation

- Defines a typed, signed `HardwareAttestationEnvelope` with provider/platform/key identity, runner/environment/job/package/receipt bindings, environment manifest and profile digests, measurement and quote digests, boot state, firmware version, nonce, and issue/expiry timestamps.
- Canonicalizes the unsigned payload before passing it to an injected signature verifier.
- Requires an injected trust-root authorizer, atomic nonce consumer, and runner revocation checker.
- Enforces an explicit provider/platform allowlist, timestamp freshness and expiry, acceptable boot state, and exact binding to the Milestone 211 `ExecutionJob` and `ExecutionReceipt`.
- Produces a content-addressed `RunnerAttestationReceipt` with explicit blockers and tamper detection.
- Fails closed when signature verification, trust-root authorization, nonce consumption, or revocation checks fail.

## Security boundary

This milestone does **not** generate or parse real TPM, Intel TDX, AMD SEV-SNP, or other hardware quotes. It does not ship vendor trust roots, platform certificates, production key material, a hardware verifier, or a production revocation/nonce service. Those must be supplied and independently operated by a deployment.

Synthetic tests use callback stubs. They demonstrate policy and binding behavior only; they are not hardware-attestation evidence.

A verified platform attestation establishes only that a trusted external verifier accepted a platform measurement and its bound claims. It does not establish that the executed program is correct, that the mathematical reasoning is sound, that a Lean theorem is semantically equivalent to the intended conjecture, or that any Millennium Problem has been solved.

## Proof-state invariants

- Hardware runner identity is a separate assurance signal.
- Execution acceptance remains distinct from mathematical proof acceptance.
- No proof-validity or theorem-resolution state is promoted by this module.
- No Millennium Problem dossier is upgraded solely because a runner attestation verifies.

## Validation

- 17 synthetic tests authored.
- Tests have not been executed or confirmed passing in this PR.
- CI status must be checked on the PR; no pass is claimed.

## Next milestone

Milestone 213 should compare proof artifacts and execution evidence across independent runs, detecting source, theorem-statement, environment, kernel-result, and semantic-binding disagreements without treating byte equality as mathematical equivalence.
