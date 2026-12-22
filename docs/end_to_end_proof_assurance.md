# End-to-End Proof Acceptance and Assurance Integration

## Purpose
Milestone 181 connects two existing assurance layers: integrated proof acceptance and external proof audit. It creates a deterministic, read-only handoff report showing which cases are eligible for a final human mathematical decision and which remain blocked or rejected.

## Pipeline
1. Upstream formal integrity, authenticated kernel attestation, independent kernel replay, execution-environment assessment, and independent mathematical review are reconciled by `integrated_proof_acceptance`.
2. External audit records are evaluated against the exact integrated-acceptance report by `external_proof_audit`.
3. `end_to_end_proof_assurance` verifies both reports, their digests, exact case-set equality, and claim/candidate identity bindings.
4. It emits one case-level decision and a portfolio summary.
5. Reports may be appended to a digest-validated, append-only in-memory registry.

## Case decisions
- `READY_FOR_FINAL_HUMAN_DECISION`: upstream integrated acceptance authorized external review and the exact-bound external audit accepted the case.
- `BLOCKED`: required upstream or external-audit conditions remain unresolved.
- `REJECTED`: the integrated review or external audit rejected the case.

Portfolio decision is `ALL_CASES_READY_FOR_FINAL_HUMAN_DECISION` only when every case reaches the handoff state. Any other portfolio remains `PORTFOLIO_REQUIRES_REVIEW`.

## Integrity and safeguards
- Requires exact external-audit reference to the integrated acceptance report digest.
- Requires external audit to cover exactly the same case IDs.
- Reconciles claim and candidate IDs for every case.
- Carries upstream blockers and audit findings forward.
- Preserves evidence digest references from both upstream reports.
- Uses SHA-256 digests for case assessments, reports, and append-only registry validation.
- Rejects duplicate case IDs and duplicate workflow IDs.
- Never changes claim state.

## Interpretation and limitations
A ready handoff is not a theorem acceptance, proof of mathematical truth, or declaration that a Millennium Problem is solved. It means only that the encoded upstream gates and caller-supplied external audit record permit a final human mathematical decision. Upstream limitations remain: HMAC-based identity checks establish shared-secret possession rather than real-world identity or independence; environment records may be declarations; external auditor identity and attestation are recorded but not authenticated by this module; the assurance layer does not inspect proof artifact bytes or independently execute Lean. A human decision and separate claim-governance process remain necessary.

All reports preserve `proof_validity=NOT_VERIFIED`, `theorem_resolution=NOT_ASSESSED`, and `claim_state_mutated=false`.

## Tests
Synthetic tests cover accepted, blocked, and rejected paths; exact report/case bindings; claim/candidate mismatches; digest tampering; evidence-manifest linkage; append-only registry behavior; and proof-state invariants.
