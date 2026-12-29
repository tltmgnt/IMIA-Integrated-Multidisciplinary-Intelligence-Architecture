# IMIA Ω∞ Universal Assurance Integration — Phase 1

**Status:** Initial contract implementation proposed  
**Scope:** Versioned, deterministic, non-promoting handoffs between IMIA modules.

## Why this phase exists

IMIA contains domain-specific modules for topology, bounded mathematical
computation, SAT/DRAT verification, Lean evidence, scientific experiments,
eventuality analysis, and governance. Their outputs must be traceable across
module boundaries without treating a module's successful execution as proof
that its conclusion is true.

## Shared assurance envelope

`imia.assurance_contract.AssuranceEnvelope` records:

- envelope, module, and contract-version identifiers;
- canonical SHA-256 digests of the declared input and output payloads;
- a typed validation status;
- evidence references;
- assumptions and limitations;
- finite JSON-compatible metadata.

`create_envelope` computes the payload digests and validates the resulting
record. `digest()` produces a deterministic digest of the complete envelope.

## Validation status vocabulary

- `NOT_RUN`
- `UNIT_TESTED`
- `INDEPENDENTLY_CROSS_CHECKED`
- `INDEPENDENTLY_REPRODUCED`
- `FORMALLY_VERIFIED`
- `FAILED`
- `UNKNOWN`

These labels are descriptive declarations. The envelope does not independently
verify the underlying tests, reproduction, formal proof, or evidence source.
A caller must not set a status without retaining the corresponding evidence.

## Non-promotion invariant

The envelope has no claim-promotion or authorization operation. In particular:

- a digest establishes content identity, not source authenticity;
- an evidence reference does not establish evidentiary sufficiency;
- `FORMALLY_VERIFIED` is a caller-supplied status, not a proof checker result;
- authorization remains with the existing TECT/approval lifecycle;
- Module 14.16 receipt HMAC authentication remains a separate durable
  authorization-storage security boundary.

## Module 14.16 integration boundary

PR #1061 merged opt-in HMAC-SHA-256 authentication for durable approval
receipts using host-provisioned keys. The assurance envelope must never carry
secret key material. It may reference a non-secret receipt identifier or
verification artifact, but key provisioning and MAC verification remain in
`DurableApprovalConsumptionGuard`.

## Initial acceptance criteria

1. Canonical payload digests are deterministic.
2. Input and output digests change when their payload changes.
3. Invalid digests, unsupported statuses, and non-finite/non-JSON metadata
   are rejected.
4. Envelope serialization digest is deterministic.
5. No API can authorize, approve, or promote a claim.
6. Tests run in the repository's standard CI environment.

## Limitations and next phase

This is the first interoperability primitive, not the complete Universal
Assurance Integration Engine. The next phase should add module-specific
adapters, evidence-reference resolution, version compatibility checks, and
a read-only integration report. Do not introduce automatic claim promotion,
automatic recovery, or implicit trust in caller-declared validation statuses.
