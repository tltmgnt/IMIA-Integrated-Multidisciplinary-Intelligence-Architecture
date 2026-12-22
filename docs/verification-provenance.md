# Verification provenance metadata

The provenance record binds candidate and theorem digests to a declared toolchain, dependency digest, environment and run ID. The checker compares candidate and theorem identity and rejects missing metadata, malformed digests, the producer environment and environments outside a supplied allowlist.

This is a metadata check only. Environment identifiers are self-reported; an allowlist does not authenticate a runner or prove operational independence. The dependency digest is checked for format, not against a trusted lockfile. Toolchain strings are not verified against an execution. No signature, proof acceptance, claim promotion, or independent reproduction is established.

A future milestone should bind authenticated runner attestations to actual Lean execution, pinned dependencies and an independently verified theorem statement, then integrate the result with the G6 replay gate.
