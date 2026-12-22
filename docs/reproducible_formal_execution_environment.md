# Milestone 158 — Reproducible Formal Execution Environment and Supply-Chain Assurance

## Purpose

Bind an independent Lean replay to a signed, structured description of the environment
and software supply chain used by the replay runner.

## Manifest contract

The immutable environment manifest records:

- Runner and environment identifiers.
- Operating system, OS version, and architecture.
- Lean and kernel versions.
- Kernel binary SHA-256 and project manifest SHA-256.
- Dependency-lock SHA-256.
- Exact registered source and formal-statement digests.
- OCI container image digest and build-provenance SHA-256.
- Explicit measurement origin: `RUNNER_DECLARED`.

The manifest is canonicalized as deterministic JSON and signed with HMAC-SHA256.
The verifier uses a caller-configured trust-key map. HMAC authentication demonstrates
that a configured shared-key holder signed the declaration; it does not establish
the holder's identity or independently measure the environment.

## Assessment

`assess_reproducible_environment` binds the signed manifest to the original
kernel attestation and the independent replay record. It checks the replay runner
and environment IDs, runner distinctness, toolchain and kernel versions, kernel
binary and project manifest digests, source digest, and successful independent
replay status.

Assessment outcomes:

- `ENVIRONMENT_ATTESTED`: signature and declared cross-record bindings match.
- `ENVIRONMENT_UNAUTHENTICATED`: trusted key is absent or signature fails.
- `ENVIRONMENT_MISMATCH`: one or more bindings or replay prerequisites fail.
- `ENVIRONMENT_INCOMPLETE`: reserved for future incomplete-evidence workflows.

Append-only assessment records are digest-validated and preserve
`proof_validity=NOT_VERIFIED` and `claim_state_mutated=false`.

## Security and reproducibility limits

This milestone validates signed declarations and content identities. It does not:

- Provision or inspect a sandbox, VM, container, host, or hardware root of trust.
- Independently measure binaries, operating-system state, dependencies, or image layers.
- Verify that a container image or build-provenance document is genuine.
- Execute Lean, inspect kernel logs, parse proof terms, or establish theorem truth.
- Prove organizational independence of runner operators.
- Establish bit-for-bit reproducibility across different platforms.

A future trusted execution adapter should collect measurements from an independently
controlled verifier, validate OCI image and build attestations against an explicit
trust policy, and preserve raw measurement evidence. Until then, all environment
fields remain runner-declared even when the HMAC is valid.

## Example

```python
from imia.reproducible_execution_environment import (
    ExecutionEnvironmentManifest, sign_environment_manifest,
    assess_reproducible_environment,
)

manifest = ExecutionEnvironmentManifest(
    manifest_id="replay-manifest-001",
    runner_id="runner-b",
    environment_id="env-b",
    operating_system="Linux",
    operating_system_version="6.x",
    architecture="x86_64",
    lean_version="4.12.0",
    kernel_version="Lean 4.12.0",
    kernel_binary_sha256="a" * 64,
    project_manifest_sha256="b" * 64,
    dependency_lock_sha256="c" * 64,
    source_sha256="<registered-source-sha256>",
    statement_sha256="<registered-statement-sha256>",
    container_image_digest="sha256:" + "d" * 64,
    build_provenance_sha256="e" * 64,
)
signed = sign_environment_manifest(
    manifest, key_id="runner-b-key", shared_secret=trusted_secret,
)
assessment = assess_reproducible_environment(
    signed, trusted_keys=trusted_keys,
    original_attestation=original_attestation,
    replay=independent_replay_record,
)
```

## Validation

The test suite uses synthetic records and fake runners. Tests validate schema,
signature, digest and identity binding, replay gating, and append-only semantics.
They do not execute Lean or attest a real machine.
