# Persistent Lean execution

Use `execute(certificate, artifact, database)` to regenerate-check an
export and run the local Lean executable on its exact source. The SQLite
history records the certificate and artifact fingerprints, version output,
status and bounded diagnostic output. `history` checks record digests.

Statuses: CHECKED means the local executable returned zero; FAILED means
nonzero; TIMEOUT and ERROR do not discharge an obligation. Invalid exports
are rejected before execution. The caller must provision a trusted Lean
installation and writable database. A version string and digest do not
authenticate the executable or prevent database tampering. Records are not
independent attestations, and CHECKED does not certify a general theorem.
The existing review registry is not automatically updated by this module.

Tests use mocked subprocesses; actual Lean execution requires an installed
toolchain. Future work: authenticated execution provenance, review registry
integration, and formalization of polynomial semantics.
