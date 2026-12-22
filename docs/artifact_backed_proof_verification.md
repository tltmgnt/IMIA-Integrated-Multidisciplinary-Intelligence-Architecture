# Milestone 186 — Artifact-Backed Proof Verification and Semantic Conformance

## Purpose

This milestone moves selected checks from caller-declared digests to inspection of
actual source and replay-manifest bytes supplied to the verifier. It adds a
conservative static Lean inventory, dependency-closure validation, and exact
binding of replay manifests to source, statement, kernel, project, and execution
digests.

## API

- `ProofArtifactSpec`: expected problem/statement/version, exact statement and
  source digests, target declaration, expected imports/axioms, assumptions,
  dependency IDs, and a reviewed proposition mapping reference.
- `inspect_lean_source(spec, source_bytes)`: hashes the actual bytes, inventories
  declarations/imports/axioms, flags undeclared or missing inventory entries,
  and detects lexical `sorry`/`admit` tokens after basic comment stripping.
- `validate_dependency_closure(specs)`: rejects duplicate/missing dependencies
  and cycles; returns deterministic topological order.
- `verify_replay_artifact(...)`: parses canonical JSON manifest bytes and checks
  exact source, statement, problem, artifact, kernel binary, project manifest,
  and execution-result digest bindings.

## Security and semantic limits

This is not a Lean parser, elaborator, or kernel. The source inventory uses
conservative regular expressions; nested comments, macros, syntax extensions,
namespaces, generated declarations, and Lean elaboration semantics require the
actual Lean toolchain. A declaration-name match does not establish that its
type is the intended mathematical proposition. The reviewed proposition digest
and attestation are recorded references, not cryptographically authenticated
reviewer identity or a machine-checked source-to-statement equivalence proof.

The expected import/axiom inventories must come from an independently reviewed
policy. Inventory conformance cannot prove that transitive imports contain no
additional axioms, unsafe declarations, admitted results, or trust-boundary
changes. This milestone does not itself execute Lean, inspect a compiled kernel
binary, verify build provenance, or authenticate the runner that produced an
execution-result digest. Replay manifest binding is integrity checking, not
proof that the claimed execution actually occurred.

A positive result is only `STATIC_INVENTORY_CONFORMANT` or
`REPLAY_ARTIFACT_BOUND_REQUIRES_EXTERNAL_PROOF_REVIEW`. Neither is proof
acceptance. Full assurance still requires parser/elaborator/kernel-backed
inspection, authenticated build and runner provenance, transitive dependency
and axiom analysis, semantic proposition equivalence, independent reproduction,
and qualified human mathematical review.

All outputs preserve:
- `proof_validity = NOT_VERIFIED`
- `theorem_resolution = NOT_ASSESSED`
- `claim_state_mutated = false`
