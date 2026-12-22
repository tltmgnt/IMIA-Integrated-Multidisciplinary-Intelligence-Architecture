# IMIA Milestone 203 — Automated Remediation Evidence Validation

## Objective

Validate actual remediation artifact bytes against signed evidence digests, confirm that the exact evidence record was previously appended to the Milestone 202 registry, and then delegate signature and organization-independence checks to the Milestone 201 trusted verifier.

## Validation sequence

1. Validate the problem/gate/acceptance-criteria binding.
2. Require the evidence record to exist exactly in the append-only registry.
3. Obtain the actual artifact bytes keyed by evidence ID.
4. Recompute SHA-256 from those bytes; reject missing, empty, non-byte, or mismatched artifacts.
5. Pass only byte-validated and registry-recorded evidence to the Milestone 202 reassessment workflow.
6. Milestone 201 verifies signatures using the configured external trust service and requires distinct verified organizations.
7. The registry appends a resolution event only when the upstream gate evaluator accepts remediation.

## Important boundaries

- No Lean code is executed by this module. Untrusted mathematical code must be run by a separate isolated runner.
- The injected signature verifier is a trust-service contract, not a locally implemented identity system.
- A passing artifact check proves only byte/digest consistency and recorded provenance.
- A cleared remediation gate is not theorem equivalence, proof correctness, or Millennium Problem resolution.
- Portfolio reports require canonical six-problem ordering. Missing registries remain blocked.

## Acceptance criteria

- Recompute digest from actual bytes rather than trusting caller-supplied digest strings.
- Require exact matching registry evidence record before validation.
- Fail closed on missing/empty/tampered artifacts and absent verifier.
- Reject cross-problem, duplicate, and path-like evidence identifiers.
- Require independent organizations through Milestone 201.
- Persist reassessment and resolution through Milestone 202 only after accepted verification.
- Preserve `proof_validity=NOT_VERIFIED`, `theorem_resolution=NOT_ASSESSED`, and `claim_state_mutated=false`.

## Test scope

Twenty-five synthetic unit tests cover artifact-byte validation, digest mismatch, registry provenance, signature verifier behavior, organization diversity, replay/duplicate handling, six-problem portfolio behavior, and proof-state invariants. They are authored but not claimed as executed or passing.
