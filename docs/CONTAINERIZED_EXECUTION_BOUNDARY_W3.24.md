# W3.24 — Containerized Execution Boundary

## Scope

W3.24 adds an OCI runtime adapter for the fixed, bounded IMIA worker. The caller
must supply an immutable image reference of the form
`repository/name@sha256:<64 lowercase hex characters>`. The supplied image
must contain the installed IMIA package and the worker entry point.

The adapter discovers Docker or Podman, checks the client version, and invokes
the runtime with an argument vector and no shell. It does not silently fall back
to the weaker same-host subprocess backend. Missing runtimes and invalid image
references fail closed.

## Enforced runtime request

- No container network (`--network=none`).
- Read-only container root filesystem.
- All Linux capabilities dropped.
- `no-new-privileges`.
- Non-root UID/GID 65532:65532.
- Bounded memory, CPU quota, PID count, file size, open files, and wall time.
- A bounded no-exec, nosuid, nodev tmpfs at `/tmp`.
- Only a temporary workspace is bind-mounted; no home directory, host root,
  runtime socket, or Docker socket is mounted.
- Container is removed after execution.

The worker also receives its existing POSIX resource limits. The adapter
validates output schema, problem digest, and result digest before comparing
against the retained primary experiment. Failures remain insufficient evidence.

## Image build and deployment

Build from repository root:

```sh
docker build -f containers/worker/Dockerfile -t imia-worker:local .
docker image inspect imia-worker:local --format '{{index .RepoDigests 0}}'
```

Use the returned immutable digest as the `image` argument. Do not deploy
`latest` or a mutable tag. The sample Dockerfile uses a slim Python base;
production release engineering must pin the base image by digest, scan it,
publish a signed image, and retain its SBOM before treating it as a trusted
artifact. This milestone does not claim those supply-chain controls exist.

## Security boundary and residual risks

An OCI container on the same machine shares the host kernel. The runtime daemon,
host kernel, host administrator, and image supply chain remain trusted. A
container is not a VM, separate host, hardware attestation, or a complete
defence against kernel/runtime vulnerabilities. Docker daemon access may confer
host-root-equivalent authority; this worker never mounts the daemon socket.
The temporary bind mount is writable by the non-root worker and is limited to
the generated workspace path, but host-side permissions and runtime policy
remain relevant. Runtime-specific enforcement must be verified on each
supported deployment platform.

The adapter requests the security flags explicitly and treats runtime
rejection as a failed execution. It does not claim that a CLI flag is proof of
effective kernel enforcement. Production deployments should additionally use
a hardened seccomp profile, AppArmor/SELinux policy, rootless runtime where
appropriate, signed image provenance, external watchdog, and host-level
monitoring. No Windows equivalence is claimed.

## Epistemic and governance boundary

A matching containerized result is computational reproduction under a declared
same-host container boundary. It is not empirical replication, cross-host
independence, or scientific truth. Runtime and host metadata are locally
observed, not cryptographic attestation. TECT human review remains mandatory.
No automatic knowledge promotion or policy activation occurs.

## Tests

Mocked runtime tests verify digest pinning, security flags, fail-closed runtime
discovery, resource-bound validation, problem identity, and nonzero exit
handling. A real container integration test is deployment-dependent and is
not claimed by the mocked tests.
