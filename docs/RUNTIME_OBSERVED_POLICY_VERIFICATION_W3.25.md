# W3.25 — Runtime-Observed Policy Verification

## Change

W3.25 changes container execution from a single `docker run` request to a
create → inspect → verify → start → wait → remove lifecycle. The worker is
not started until Docker Engine's inspect response confirms the requested
container configuration.

The verifier checks the selected digest-pinned image reference, non-root
identity, no network, read-only root filesystem, dropped capabilities,
no-new-privileges, memory/CPU/PID limits, tmpfs policy, file/open-file limits,
non-privileged mode, and exactly one writable bind mount to the temporary
workspace. Any mismatch fails closed, prevents worker start, and attempts
container cleanup.

## Evidence record

A successful execution retains:
- Docker client version and container identifier is used internally for the
  lifecycle (not treated as a trusted identity claim).
- SHA-256 digest of the inspect payload.
- Individual policy check outcomes and verification status.
- Image reference, declared resource limits, worker output and stream digests,
  exit code, elapsed time, and result comparison.
- Explicit `cryptographic_attestation=false` and `signature=null`.

The inspect payload is locally observed runtime configuration, not proof that
the kernel enforced every control throughout execution. The evidence is not
signed, hardware-backed, remotely witnessed, or independently authenticated.
The Docker daemon, host kernel, host administrator, and image supply chain
remain trusted.

## Runtime support

This milestone deliberately narrows runtime-observed verification to Docker
Engine because the verifier relies on Docker inspect field semantics. Podman
is rejected rather than accepted without equivalent inspect normalization and
tests. Existing image digest pinning remains mandatory.

## Epistemic boundary

Runtime policy verification establishes that the Docker daemon reported the
required configuration before start. It does not establish empirical
replication, cross-host independence, or scientific truth. TECT human review
remains mandatory; no automatic knowledge promotion or policy activation.

## Validation

Mocked regression tests cover valid inspect data, relaxed network/read-only
settings, verification-before-start ordering, fail-closed behavior, and
nonzero worker exit. These tests do not replace live Docker integration tests
on a hardened runner.
