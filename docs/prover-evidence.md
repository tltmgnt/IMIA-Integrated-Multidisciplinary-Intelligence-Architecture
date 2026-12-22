# Independent prover evidence
Milestone 124 adds an evidence gate on top of execution correspondence.
Each reachable obligation requires a matching execution statement and an
attestation accepted by a caller-supplied verifier under an independently
configured policy. Candidate, theorem, result, toolchain, dependency,
environment and assumption checks reuse the existing evidence assessment.

## Trust boundary
The caller must independently configure the policy, producer environment,
and verifier. The verifier must authenticate the exact statement bytes and
establish that the recorded execution actually occurred in the claimed
independent environment. Distinct environment identifiers alone do not
establish independence. The module does not launch a prover, authenticate
an environment by itself, or interpret prover output. The caller must ensure
the result bytes represent the claimed prover outcome and that the theorem
corresponds to the intended mathematical statement.

The graph gate requires evidence for every reachable obligation; missing or
inconsistent evidence blocks review readiness. Acceptance is not a proof of
the mathematical claim. Proof validity remains NOT_ASSESSED.

## Tests
Run python -m unittest discover -s tests -p 'test_prover_evidence.py'.
The tests use a stub verifier, not a real prover or independent execution.
