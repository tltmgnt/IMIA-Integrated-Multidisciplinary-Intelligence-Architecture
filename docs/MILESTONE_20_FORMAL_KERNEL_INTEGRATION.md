# IMIA Milestone 20 — Autonomous Mathematical Proof Verification & Kernel Integration Ω

## Objective

Provide a reusable pathway that executes a real Lean compiler/kernel check for a
researcher-supplied theorem artifact, records reproducibility metadata, and links
the result to IMIA's existing proof/evidence registry without automatic claim
promotion.

## Existing foundation

The repository already contains narrow Lean runners for generated identity and
polynomial obligations, plus `formal_verification.py` and `ProofRegistry`.
This milestone generalizes the interface; it does not claim to introduce the
repository's first Lean execution.

## Workflow

1. Discover Lean, Lake, Coq, and Z3 executables and record their availability/version.
2. Require an existing UTF-8 Lean source file and an explicitly named theorem.
3. Reject unresolved `sorry`, `admit`, or `admitted` tokens before execution.
4. Fingerprint the proof source and caller-declared dependency files with SHA-256.
5. Run the Lean executable directly (no shell) with a bounded timeout.
6. Preserve compiler exit code, stdout, stderr, executable path, and version.
7. Create a digest-bound formal-check record; attach it to a known ProofRegistry
   claim through the existing registration API when requested.
8. Recheck source/dependency fingerprints and optionally rerun a previously
   successful artifact to test reproducibility.

## Status semantics

- `FORMAL_CHECK_PASSED`: Lean returned exit code zero for this exact source in
  the recorded environment.
- `FORMAL_CHECK_FAILED`: Lean ran and returned a nonzero exit code.
- `FORMAL_CHECK_NOT_RUN`: Lean was unavailable, failed version discovery, timed
  out before a compiler result, or could not be executed.
- `TIMEOUT` and `EXECUTION_ERROR` preserve operational failure detail in the
  record status when applicable.

A zero exit code is a real formal check of the encoded Lean declaration, not
automatic proof that it faithfully represents a natural-language or scientific
claim.

## Reproducibility and dependency boundary

The source and explicitly supplied dependency files are fingerprinted. The Lean
binary path and version are recorded. The module does not resolve or lock Lake
packages, prove that the caller-supplied dependency list is complete, or bind
every imported module to those hashes. Projects requiring Mathlib or other
packages must run in their controlled project environment and supply accurate
dependency provenance. Coq and Z3 are detected only; this milestone executes Lean.

## Governance

Formal-check records attach to a claim as evidence but do not change its status.
Statement-fidelity review, imported-axiom review, dependency/environment review,
and independent governance remain required. A successful compiler check is not
scientific acceptance, and no TECT-X transition is automatic.

## Validation

Run:

```bash
pytest tests/test_formal_kernel.py
pytest
```

Tests mock the external process to verify command handling and record semantics.
They do not substitute for CI using a pinned real Lean toolchain. The existing
real-Lean workflow should be extended or run against this milestone before merge.
