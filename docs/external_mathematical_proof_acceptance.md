# Milestone 196 — External Mathematical Proof Acceptance Gate

## Purpose

Create a conservative, digest-bound package gate for the six open Millennium
Problem campaigns. This is a package-completeness and evidence-consistency
check, not a theorem prover, identity service, external certification authority,
or mathematical acceptance decision.

## Required package bindings

Each problem package binds the exact statement ID/version and digest, candidate,
Lean source, proof artifact, theorem declaration, toolchain, environment,
build, project, axiom audit, dependency audit, independent-validation report,
and final portfolio report. Two reviewer declarations from distinct declared
organizations and two replay declarations from distinct declared runners and
environments are required. All evidence digests must be SHA-256 formatted.

## Blocking conditions

The gate rejects missing/duplicate problem packages, mismatched portfolio
digests, malformed digests, non-conformant axiom audits, open dependency audits,
unresolved obligations, forbidden constructs, reviewer rejection or
inconclusive decisions, duplicate reviewer evidence, replay rejection or
inconclusive status, and replay receipts that do not bind the exact source,
proof artifact, toolchain, environment, build, and project digests.

## Critical trust boundary

Reviewer identity, organizational independence, signatures, runner identity,
and `KERNEL_ACCEPTED` replay status are caller-supplied declarations in this
milestone. A digest-shaped attestation is not a verified digital signature.
A replay receipt is not proof that Lean actually ran. The module does not read
artifact bytes, parse Lean, inspect axioms from source, or invoke a kernel.
A future trusted service must verify signatures and independently reproduce
the exact build and kernel result before any stronger acceptance state.

## Output semantics

Positive output is
`SIX_PACKAGES_COMPLETE_UNAUTHENTICATED_REVIEW_ONLY`. Per-problem output is
`COMPLETE_UNAUTHENTICATED_REVIEW_PACKAGE`. These mean only that the supplied
metadata satisfies the package contract. The report permanently preserves
`proof_validity=NOT_VERIFIED`, `theorem_resolution=NOT_ASSESSED`, and
`claim_state_mutated=false`. It does not certify or solve any problem.

## Test coverage

The synthetic test suite covers six-problem coverage, duplicates, solved
problem exclusion, exact portfolio binding, reviewer count/organization/
decision/evidence uniqueness, replay count/runner/environment/decision/
artifact binding, axiom and dependency audit gates, unresolved obligations,
forbidden constructs, digest validation, deterministic output, and tamper
detection.
