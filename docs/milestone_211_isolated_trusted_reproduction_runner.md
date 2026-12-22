# IMIA Milestone 211 — Isolated Execution and Trusted Reproduction Runner

## Objective

Move from signed declarations of reproduction to execution receipts bound to the exact Milestone 210 package. This milestone defines a dispatch boundary for a trusted external runner; it deliberately does not execute arbitrary research code in the IMIA application process.

## Architecture

1. Validate the canonical `ReproductionPackage` from Milestone 210.
2. Require a named, preconfigured runner profile. The profile pins the toolchain-manifest digest and bounds runtime and output size.
3. Require the exact four input artifacts (source, project manifest, toolchain manifest, environment manifest); reject missing, extra, non-byte, or digest-mismatched inputs.
4. Dispatch a typed job to an injected `ExecutionBackend`.
5. Validate the backend response, environment digest, isolation class, network-disabled declaration, timestamps, exit status, timeout and expected result digest.
6. Emit a content-addressed `ExecutionReceipt` with output digests and explicit blockers.

## Security boundary

- No shell command, executable path, or arbitrary command-line argument is accepted from the caller.
- This module does not spawn a local process. The backend must dispatch to a separately isolated container or VM and enforce the profile limits.
- The backend's network-disabled and isolation fields are assertions until authenticated by an external trust service or hardware-backed attestation.
- Output bytes are hashed and bounded in the receipt; raw stdout/stderr are not embedded.
- The receipt digest detects accidental or post-creation mutation but is not a signature. A trusted runner identity and signature service must authenticate it before it is accepted as an institutional attestation.
- A successful process and matching output digest establish execution reproducibility only. They do not establish theorem correctness, semantic equivalence, Lean kernel acceptance, or external proof certification.

## Integration

The receipt can be converted to a Milestone 210 `ReproductionAttestation` only by a trusted adapter that binds the receipt digest and obtains an authorized institutional signature. This milestone does not invent reviewer identity, institutional independence, key custody, or signing authority.

## Validation status

Twenty-five synthetic tests are authored. They exercise allowlisted profile enforcement, exact artifact binding, backend dispatch, environment and isolation checks, timeout and exit handling, output limits, digest integrity, and proof-state separation. They have not been executed in this change; no CI result is claimed.

## Proof-state invariants

- `proof_validity = NOT_VERIFIED`
- `theorem_resolution = NOT_ASSESSED`
- `claim_state_mutated = false`

## Known limitations / next work

A production backend, container/VM orchestration, network namespace enforcement, CPU/memory/process quotas, hardware-backed runner attestation, trusted receipt signatures, durable job queue, and operational multi-institution deployment are not implemented here. Next milestone should bind runner identity and environment measurements to hardware-backed attestations and authenticated trust roots.
