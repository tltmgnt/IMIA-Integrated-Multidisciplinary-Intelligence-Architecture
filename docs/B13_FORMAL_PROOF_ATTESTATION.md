# B13 — Lean/Coq Formal-Proof Attestation Adapter

B13 adds a strict adapter for proof-build attestations produced by an
independent Lean or Coq workflow. It does **not** claim that an artifact is a
proof merely because a file exists or metadata says a build passed.

## Required attestation

Each record identifies:

- assistant and exact toolchain version;
- theorem identifier and SHA-256 digest of its canonical statement;
- source commit, proof-artifact digest, and dependency-lock digest;
- exact build command, workflow name, and run identifier;
- explicit assumptions;
- separate build and kernel-check outcomes.

The adapter compares the source commit and theorem-statement digest with the
expected values supplied by the caller. A stale commit, changed theorem
statement, failed build, or missing kernel check blocks validation.

## Meaning of FORMAL_ARTIFACT_VALIDATED

This status means only that all declared metadata gates are internally
consistent and the submitted record reports successful build and kernel
checks. It does **not** mean this Python adapter ran Lean/Coq, authenticated
the CI run, verified a signature, checked the dependency lock against a
trusted registry, or independently established the theorem.

A production deployment must obtain attestations from a trusted CI identity,
verify signed provenance (for example, an OIDC-backed signed build
attestation), independently recompute artifact and dependency digests, and
re-run the proof assistant's kernel check in a controlled environment.
The current adapter deliberately marks attestation authenticity and proof
execution as false.

## Relationship to B12 and mathematical review

B13 supplies a formal-artifact validation input. It does not replace B12's
claim-level obligation graph or its independent human-review gate. A formal
artifact must still be matched to the exact obligation statement, its
assumptions must be reviewed, and mathematical scope must be stated.

Finite rational matrix checks, SageMath differential tests, or numerical
experiments remain computational evidence. They do not establish a global
theorem about Nakajima quiver varieties, quotient construction, smoothness,
or other geometric properties.

## API

Use `validate_formal_proof_attestation` with an attestation mapping, the
expected source commit, and the expected theorem-statement digest. The
returned record is content-fingerprinted; the fingerprint detects mutation
but is not a signature or proof of provenance.

The JSON Schema is
`schemas/formal-proof-attestation-v1.schema.json`. The dedicated workflow
runs adapter tests and lint; it does not manufacture a Lean/Coq attestation
or represent fixture data as a real formal proof.
