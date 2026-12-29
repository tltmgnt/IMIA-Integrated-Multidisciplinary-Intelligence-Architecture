# IMIA Ω∞ Universal Assurance Report Engine — Phase 3

**Status:** Implementation proposal; verification pending  
**Inputs:** Phase 1 assurance envelope (#1062), Phase 2 evidence resolver (#1063)

## Purpose

The Universal Assurance Report Engine (UARE-Ω) joins an immutable module
assurance envelope with bounded evidence-resolution outcomes and caller-supplied
verification records. It produces a deterministic, machine-readable report and
an explicit list of unresolved obligations.

## Reported dimensions

- Envelope validity and canonical envelope digest.
- Exact module/contract-version compatibility when a version registry is supplied.
- Per-reference artifact resolution status, including missing, ambiguous, and
  non-verified evidence.
- Verification receipt assertions and their evidence identifiers.
- Formal proof status, independent reproduction status, and approval-receipt
  authentication status as separately represented inputs.
- Warnings and errors for incomplete or contradictory assurance information.

## Critical trust boundaries

This engine is observational only.

- A file digest match proves byte equality against a caller-declared digest;
  it does not prove authorship, provenance, scientific correctness, or
  independence.
- Verification receipt statuses are caller-supplied assertions. The report
  labels them as not independently authenticated.
- Approval receipt status is supplied by the caller. This engine does not
  verify Module 14.16 HMACs or read host-provisioned keys.
- Formal proof status and independent reproduction status are distinct fields;
  neither is inferred from a unit-test result.
- A report digest is a content hash, not a digital signature.
- The engine never promotes claims, changes TECT state, grants permission,
  or authorizes actions. Human review remains required even when all supplied
  checks appear complete.

## Acceptance criteria

1. Join envelope evidence identifiers to resolver results without silently
   selecting among duplicate identifiers.
2. Report missing, ambiguous, mismatched, unsafe, oversized, and other
   non-verified evidence outcomes.
3. Detect resolver results not referenced by the envelope.
4. Check exact contract versions only when an explicit registry is provided.
5. Preserve proof, reproduction, receipt, and approval status as distinct
   dimensions; reject unknown status vocabulary.
6. Serialize deterministically and expose a stable report digest.
7. Keep claim promotion and authorization disabled by construction.
8. Pass focused tests for complete, incomplete, ambiguous, invalid, and
   caller-asserted verification cases.

## Verification ledger

- Implementation: `src/imia/universal_assurance_report.py`
- Tests: `tests/test_universal_assurance_report.py`
- Documentation: `docs/IMIA_OMEGA_UNIVERSAL_ASSURANCE_REPORT_ENGINE.md`
- Local test execution: NOT PERFORMED.
- Exact-head CI: pending.
- Independent clean-checkout reproduction: pending.

## Next phase

Add a separately reviewed adapter for Module 14.16 durable approval receipts.
The adapter must verify HMAC authentication using the existing host-provisioned
key boundary and return a typed verification result; it must not expose key
material to the report engine. Then add cross-module integration tests and
independent reproduction.
