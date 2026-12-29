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


## Ω∞ repair extension — eventuality and boundary assurance

**Status:** IMPLEMENTED IN BRANCH; EXACT-HEAD VERIFICATION PENDING.

The GTP-01 repair identified and corrected permissive input-boundary behavior:
required contract fields and formalization status are now mandatory; unknown
fields are rejected; v1 conclusion text must exactly equal the submitted
proposition; and theorem self-dependencies are rejected. Regression tests cover
these cases.

A 23-event GTP-local eventuality overlay is stored in
`research/general-theorem/EVENTUALITY_CATALOG.json`, with its Draft 2020-12
schema and fail-closed validator. It covers malformed and stale input, duplicate
identity, registry dependency failures, assumption conflicts/inactivity,
missing/stale evidence, timeout, cancellation, resource limits, partial writes,
restart/replay, migration, concurrency, cross-language disagreement, stale CI,
and unknown events.

All local event IDs remain `UNCLASSIFIED` relative to canonical E001–E160.
No canonical mappings are self-assigned. All six coverage dimensions remain
NOT_TESTED for all 23 entries. The catalog validator verifies inventory shape
and classification safety; it does not establish per-event runtime coverage.

The existing Rust `assurance::eventuality::EventJournal` is the intended durable
lifecycle primitive. Direct GTP event emission into that journal is not yet
implemented. Per-event fault injection, recovery replay, cross-language
conformance, independent reproduction, and Lean/Rust refinement remain pending.

**Reusable distinction:** a valid theorem contract is not a formalized theorem;
a formalized theorem is not a kernel-checked proof; a kernel-checked proof is
not independent reproduction; and none of those statuses may be inferred from
catalog validation or CI success alone.


## Rust EventJournal scoped GTP append adapter

Commit `1a595eba820a7a7c8bc109a7807614571e049ba4` adds
`EventJournal::append_gtp_scoped`. It accepts only GTP-01-001 through
GTP-01-023, stores the local scope identifier in the event type, and forces the
canonical event ID to remain `UNCLASSIFIED`. The existing EventRecord validation
continues to prohibit unclassified-event evidence promotion. Rust regression
tests cover a valid local append and rejection of an out-of-range local ID.

This is a Rust-side scoped append adapter into the existing journal, not yet a
Python-to-Rust bridge or a complete per-event lifecycle integration. The tests
must pass on the exact PR head before this control is counted as verified.
