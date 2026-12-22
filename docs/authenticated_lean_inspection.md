# Milestone 188 — Authenticated Lean Inspection Adapter and Provenance

## Objective

Bind a Lean-native semantic/dependency inspection report to an exact request,
source, project manifest, Lean/kernel toolchain, invocation description, runner,
execution interval, and signed execution envelope. Preserve replay resistance
and conservative theorem-state invariants.

## Files

- `src/imia/authenticated_lean_inspection.py`
- `tests/test_authenticated_lean_inspection.py`
- `docs/authenticated_lean_inspection.md`

## Evidence model

1. A `LeanSemanticPolicy` defines the reviewed theorem and allowed dependency policy.
2. `build_inspection_request` creates an immutable request binding the policy
   digest, statement version/digest, source digest, project manifest, kernel
   binary, toolchain versions, invocation digest, nonce, and request time.
3. A configured inspection adapter produces the existing
   `LeanNativeInspection` report.
4. The runner signs a `LeanInspectionEnvelope` with HMAC-SHA256. The envelope
   binds the request digest, exact report digest, runner/adapter IDs, environment,
   invocation, timestamps, exit code, and stdout/stderr digests.
5. `assess_authenticated_inspection` verifies the HMAC, all exact bindings,
   time window, exit status, and the underlying semantic policy assessment.
6. `append_inspection_evidence` accepts only conformant authenticated results
   and rejects duplicate inspection IDs and replayed nonces.

## Decisions

- `AUTHENTICATED_INSPECTION_EVIDENCE_RECORDED_REQUIRES_EXTERNAL_REVIEW`
- `AUTHENTICATED_INSPECTION_BLOCKED`
- `UNAUTHENTICATED`

A conformant decision records provenance for a Lean-native inspection report.
It does not establish theorem truth or mathematical completeness.

## Security and integration limits

- This module validates signed envelopes; it does not itself launch Lean, read
  source files from disk, inspect processes, or measure the host environment.
- HMAC proves possession of a configured shared secret, not real-world identity,
  organizational independence, non-collusion, or that a genuine Lean kernel ran.
- The adapter must independently produce the structured declaration type,
  transitive imports, axiom dependencies, and unresolved dependency report.
- The in-memory registry is process-local. Production replay protection requires
  durable, transactional storage with concurrency control and key rotation.
- The invocation and stdout/stderr are represented by caller-supplied digests;
  this module does not retrieve or inspect those bytes.
- Timestamp validation limits stale/future envelopes but does not provide a
  trusted clock or trusted timestamping authority.
- A passing semantic report remains subject to independent artifact inspection,
  proof review, and mathematical acceptance.

## Proof-state safeguards

Every assessment preserves:

- `proof_validity = NOT_VERIFIED`
- `theorem_resolution = NOT_ASSESSED`
- `claim_state_mutated = false`

No Millennium Problem solution is asserted.
