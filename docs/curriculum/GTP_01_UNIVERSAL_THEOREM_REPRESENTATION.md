# GTP-01 — Universal theorem representation

**Status:** IMPLEMENTED IN BRANCH; VERIFICATION PENDING  
**Workstream:** IMIA General-Purpose Theorem Proving  
**Baseline:** 2373be740ff3ff4d7536bdb44c397641850481d9

## Objective

Provide a stable, domain-extensible representation of theorem statements,
scope, quantified variables, definitions, assumptions, dependencies, and proof
obligations, while reusing the existing ProofRegistry for claim governance.

## Initial repository observation

IMIA already contained a Lean formal-check adapter, a proof registry,
theorem-to-claim traceability, and prerequisite auditing. The missing layer
was a common theorem input contract connecting mathematical statements and
proof obligations to those existing authorities. A parallel claim registry
would have duplicated lifecycle and governance responsibilities.

## Implementation

- Added src/imia/theorem_contract.py with deterministic serialization,
  SHA-256 integrity digest, structural validation, local dependency-cycle
  detection, and copy-on-write registration into ProofRegistry.
- Added schemas/general_theorem.schema.json.
- Added regression coverage in tests/test_theorem_contract.py.
- Added docs/GENERAL_PURPOSE_THEOREM_PROVING.md.

## Acceptance evidence

- Unit tests: NOT RUN in this authoring environment.
- JSON Schema validation: NOT RUN in this authoring environment.
- Exact-head CI: PENDING.
- Lean compilation: NOT APPLICABLE; this increment creates no Lean source.
- Axiom audit: NOT APPLICABLE; no new theorem is asserted.
- Adversarial review: PENDING.
- Independent reproduction: NOT PERFORMED.
- Claim promotion: NOT AUTHORIZED and not performed.

## Reusable lesson

A universal theorem interface should preserve the original proposition,
quantifiers, scope, assumptions, and dependencies as separate typed fields.
Proof status must remain outside the input representation and be governed by
the existing evidence and review authorities. Structural validation must not
be mistaken for mathematical validity.

## Next learning objective

GTP-02: build a human-reviewed formalization adapter that maps a theorem
contract to a pinned Lean declaration, preserving exact statement fidelity,
assumptions, imports, and source provenance.
