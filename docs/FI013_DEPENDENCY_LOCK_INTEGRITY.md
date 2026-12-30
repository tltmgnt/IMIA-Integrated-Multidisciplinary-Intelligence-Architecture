# FI-013 — dependency lock archive integrity

## Failure injected

The DRAT assurance workflow archives the Cargo-generated dependency lockfile
for later replay. FI-013 treats any absent source lockfile, absent archived
copy, invalid input type, or byte mismatch as an integrity failure.

## Implementation

- `src/imia/dependency_lock_integrity.py` compares SHA-256 digests of the
  source lockfile bytes and the archived lockfile bytes.
- `tests/test_dependency_lock_integrity.py` covers identical bytes, tampering,
  missing source/archive, invalid input type, and non-promotion boundaries.
- `.github/workflows/drat-assurance.yml` runs the contract tests and includes
  the result in the generated exact-commit manifest's final status.

## Assurance boundary

A matching digest establishes only that the archived lockfile is byte-identical
to the supplied source lockfile. It does not authenticate the package registry,
prove package publisher identity, assess vulnerabilities, establish dependency
safety, guarantee deterministic builds, or establish executable provenance.
The lockfile itself remains an input whose trustworthiness requires separate
controls.

The workflow must pass on the exact PR head and its uploaded manifest must show
`dependency_lock_integrity.valid = true` before this increment is considered
verified.
