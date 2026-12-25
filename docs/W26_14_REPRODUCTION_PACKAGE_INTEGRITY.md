# W26.14 — Content-verifiable evaluation and reproduction packages

**Implementation:** Reproducibility-package contract and tests.  
**Validation:** Pending exact-head CI. No execution or independent reproduction is claimed.

## Gap closed

W26.13 receipts bind an evaluation digest supplied by the caller. That is useful linkage, but a receipt creator must not be able to alter the evaluation report while retaining a claimed digest and have the report treated as intact. W26.14 recomputes the W26.12 report digest from its canonical contents and cross-checks the report against the frozen W26.11 manifest.

## Evaluation report verification

`verify_evaluation_report(...)` checks:
- Canonical content digest equals the report's `evaluation_sha256`.
- Report schema, release ID/version and manifest digest match the verified release.
- Per-role artifact digests exactly match the manifest.
- Required assurance-boundary flags remain explicitly false.
- Evaluation and paired-uncertainty result mappings are present.

## Reproduction package

`create_reproduction_package(...)` records:
- Exact release, manifest and evaluation digests.
- Every artifact role digest and the environment-lock artifact digest.
- Argument-vector command (not shell text), working directory, Python version, platform and implementation.
- Explicit `execution_performed=false` and `environment_provisioned=false` states.

`verify_reproduction_package(...)` detects package mutation and mismatched report, release, role digests or environment lock. `create_verified_reproduction_receipt(...)` only issues a W26.13 receipt after both the report and package pass these checks.

## Boundaries

This module does not execute commands, install dependencies, provision an isolated environment, attest a machine identity, or authenticate an external run. A package is a reproducibility specification, not evidence that its command ran. The receipt still depends on caller-declared reproduction outcome and digest. Independent execution, retained stdout/stderr, exit status, raw outputs, machine/environment attestation and genuine reviewer independence remain external acceptance requirements.

Software tests validate integrity contracts, not empirical superiority or scientific truth.
