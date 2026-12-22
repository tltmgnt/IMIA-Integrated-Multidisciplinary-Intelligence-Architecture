# Milestone 109: execution artifact capture

`imia.lean_execution_capture.capture` writes exact source bytes to a temporary
Lean file and invokes a caller-supplied trusted command prefix in a project
directory. Include dependency export commands in the same source. It captures
stdout, stderr, exit status, and SHA-256 digests in a manifest.

## Trust boundary

This is an execution capture primitive, not a sandbox or attestation service.
Lean source and command prefixes must be trusted. Run only in a separately
isolated environment with resource limits. The timeout does not provide process
tree isolation or an output-size limit. The caller must independently verify
project and toolchain manifests; the supplied digests are not checked against
installed files. Preserve returned artifact bytes in durable storage.

A successful exit does not prove a theorem: source can contain axioms, and
stdout alone does not authenticate dependency exports. The manifest is not
signed. The caller must authenticate it and bind it to the candidate, theorem,
dependency graph and execution statement before using the provenance gate.
No proof validity is inferred.

## Validation

Unit tests use a Python subprocess as a stand-in for Lean. Real Lean execution,
dependency parsing, authenticated statement production, environment verification,
and independent replay remain integration work. No production readiness is
claimed.
