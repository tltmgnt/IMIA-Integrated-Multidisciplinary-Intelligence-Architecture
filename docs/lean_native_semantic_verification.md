# Milestone 187 — Lean-Native Semantic and Dependency Verification

## Purpose

Adds a strict, digest-bound contract for structured inspection results produced
by a Lean 4 adapter operating on the elaborated environment. The report carries
the exact problem/statement/version, source digest, declaration type, axiom
dependencies, transitive imports, unresolved dependencies, Lean/kernel versions,
kernel binary digest, project manifest digest, environment digest, runner
identity, and runner-attestation reference.

## API

- `LeanSemanticPolicy`: independently reviewed expected proposition type,
  source/build identities, allowed axiom set, required imports, and forbidden
  imports.
- `LeanNativeInspection`: structured Lean-native output with canonical report
  digest and exact statement/source/environment bindings.
- `assess_lean_native_inspection`: compares the report with the policy and
  blocks semantic, axiom, import, build, or execution mismatches.
- `run_lean_native_inspection`: calls an explicitly injected Lean inspection
  adapter and validates its typed result.

## Critical limitations

This milestone defines and validates the adapter contract; it does not ship a
Lean plugin or execute Lean itself. The repository's existing
`lake env lean` runner and `#print axioms` path are available upstream, but
the new structured declaration-type and transitive-import report must be
implemented by a trusted Lean-side adapter. Caller-provided runner IDs and
attestation digests are not authenticated by this module.

String-normalized declaration-type equality is conservative metadata matching,
not a general theorem-equivalence decision. Axiom allowlists require qualified
review; Lean's trusted computing base, unsafe features, macros, imported
compiled artifacts, and build provenance need separate scrutiny.

A conformant result is only
`LEAN_SEMANTIC_REPORT_CONFORMANT_REQUIRES_EXTERNAL_REVIEW`. It does not
establish proof validity or solve a Millennium Problem.

All assessments preserve:
- `proof_validity = NOT_VERIFIED`
- `theorem_resolution = NOT_ASSESSED`
- `claim_state_mutated = false`
