# G6 candidate-specific Lean execution

Run the candidate execution adapter only after a reviewer has approved a
specification manifest that binds the intended claim, exact theorem identifier,
source path, source SHA-256, proposition, reviewer, review time, and attestation.

The adapter calls the existing reviewed-specification Lean runner and emits a
content-addressed record for each accepted, rejected, or timed-out candidate.
Failed attempts are retained as evidence; they are not silently discarded.
The record captures candidate identity, target claim identity, source digest,
Lean result, output, and the reported axiom line.

Example:

    from imia.g6_candidate_execution import execute_candidate, verify_candidate_record

    record = execute_candidate(
        "candidate-001",
        "formal/lean/Candidate.lean",
        project_dir="formal/lean",
        reviewed_specification="reviewed-specification.json",
    )
    assert verify_candidate_record(record)["matches"]

## Acceptance boundary

- LEAN_ACCEPTED means Lean accepted the exact encoded declaration under the
  configured project imports and axioms.
- It does not establish that the encoded proposition faithfully represents the
  open problem or target claim.
- The adapter does not synthesize a proof, mutate the proof registry, promote a
  claim, or certify proof validity.
- Reviewers must inspect the complete axiom report and imported dependencies.
- Only trusted reviewed Lean source should be executed; the runner is not a
  sandbox for untrusted code.

This closes one G6 execution/evidence gap: candidate-specific proof attempts are
bound to reviewed specifications and preserved reproducibly. General proof
synthesis, mathematical completeness, and independent proof review remain open.
No Millennium Prize Problem solution is claimed.
