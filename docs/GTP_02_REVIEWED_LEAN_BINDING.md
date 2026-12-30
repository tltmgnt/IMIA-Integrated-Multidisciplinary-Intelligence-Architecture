# GTP-02 — Human-reviewed theorem-to-Lean binding

## Objective

Bind an existing GTP-01 theorem contract to a reviewed Lean source file and
reuse the existing `imia.lean_sublemma_runner`. This is an adapter increment,
not a theorem parser or proof-search engine.

## Binding contract

`imia.gtp.reviewed-lean-binding.v1` records and checks:

- SHA-256 of the complete canonical GTP-01 theorem contract;
- exact proposition text and target theorem/claim identity;
- explicit assumption IDs and verbatim assumption text, plus a digest;
- explicit external dependency records, plus a digest;
- exact Lean source path and source SHA-256;
- exact import declarations;
- reviewer identity string, review timestamp, and a nonempty review attestation.

The source import list must match the reviewed list. The theorem contract must
be marked `REVIEWED` or `FORMALIZED` before a binding can be created. The
runner independently rechecks project containment, source digest, forbidden
proof-escape tokens, timeout, Lean execution, and the axiom report.

## API

Use `build_reviewed_lean_binding` to construct the manifest after expert review,
then `verify_reviewed_theorem_binding` to validate the binding and delegate to
the existing guarded runner. The result explicitly records
`HUMAN_REVIEW_ATTESTED_NOT_MACHINE_PROVED` for statement fidelity.

## Assurance boundaries

- A matching proposition string is not a semantic equivalence proof.
- Reviewer and attestation fields are review metadata, not cryptographic identity.
- A matching import list does not prove dependency soundness; inspect imported
  modules and the axiom report.
- Lean acceptance checks only the encoded declaration under its toolchain,
  imports, and axioms.
- The adapter does not mutate ProofRegistry or promote claims.
- No theorem is marked proved solely because the runner returns LEAN_ACCEPTED.
- Lean source must be trusted and reviewed; Lean execution is not a sandbox.

## Tests

`tests/test_gtp_lean_binding.py` covers positive binding, pre-review rejection,
import mismatch, missing attestation, contract/assumption/source tampering,
runner delegation, and fail-closed behavior before runner invocation.
