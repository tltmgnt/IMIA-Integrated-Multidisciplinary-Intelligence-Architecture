# IMIA Milestone 21 — Proof Integrity, Statement Fidelity & Independent Kernel Assurance Ω

## Objective

Close the gap between a compiler-checked Lean declaration and the mathematical or
scientific claim it is intended to formalize. This milestone adds a real Lean
`#print axioms` audit and a structured, reviewer-attested theorem-to-claim
traceability record.

## 1. Transitive axiom audit

`audit_lean_axioms` appends `#print axioms <theorem>` to a temporary sibling
copy of the submitted Lean file and invokes Lean in the source directory. It
records the source hash, executable path, exit code, output, parsed axiom names,
and an explicit completeness status. If Lean is unavailable, times out, fails,
or output cannot be parsed, the axiom set remains UNKNOWN—not empty.

## 2. Axiom policy

`classify_axiom_policy` compares a complete observed axiom set against an
explicit reviewer-maintained allowlist. Unexpected axioms are surfaced. An
allowlist match is not a proof of consistency or soundness; the policy is an
audit aid, not an automatic approval.

## 3. Statement-fidelity review

`register_statement_traceability_review` links:
- IMIA claim ID;
- registered formal-check evidence ID;
- exact Lean artifact SHA-256;
- reviewer identity and review-record ID;
- explicit statement-match attestation and rationale;
- assumptions considered in the mapping.

The function never infers equivalence from text similarity. An APPROVED decision
requires a passing formal check and explicit reviewer attestation that the
formal statement matches the scoped claim. The registry retains the claim's
existing state; no automatic promotion or TECT-X transition occurs.

## 4. Persistent evidence integration

The ProofRegistry now stores `AxiomAuditEvidence` alongside formal-check
evidence and theorem-to-claim traceability reviews. Each audit is bound to the
registered formal-check artifact SHA-256 and survives registry serialization,
round-tripping, and downstream invalidation operations. Failed, timed-out, and
unparsed audits remain visible rather than being silently discarded.

## 5. Integrity verification

The review verifier checks formal-check linkage, artifact hash consistency,
review decision constraints, and the ProofRegistry's structural invariants.

## Assurance boundaries

- A Lean kernel check validates the encoded declaration under the invoked
  environment; it does not prove that the encoding captures the intended claim.
- Statement fidelity is a recorded human review, not automated semantic proof.
- Axiom enumeration depends on Lean's `#print axioms` output and the active
  imports/toolchain; unparsed or incomplete output fails closed.
- The allowlist is supplied by reviewers and must be justified independently.
- This module does not execute independent second-environment reproduction;
  Milestone 20's rerun remains same-environment reproduction.
- Lean execution is not sandboxed. Only trusted/reviewed source should be run.
- Scientific acceptance remains a separate governance decision.

## Validation

Run `pytest tests/test_theorem_assurance.py` and the full suite. The tests mock
the Lean process; a pinned real-Lean CI job must also run the axiom-audit path
against a representative theorem before merge.
