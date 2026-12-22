# Milestone 142 — Candidate-specific execution evidence registry

## Purpose

Persist candidate-specific prover execution records in an append-only in-memory
registry with an explicit link to an existing proof-registry claim. This creates
a traceable record of which candidate was run, against which exact statement
and source digest, with which execution outcome.

## Binding rules

A `CandidateExecutionBinding` identifies candidate ID, proof claim ID, problem
ID, exact statement, and source SHA-256. Registration requires:
- a structurally valid `ProofRegistry`;
- an existing claim with an exact statement match;
- problem identity established by the claim ID prefix or provenance;
- candidate, problem, statement digest, and source digest matching the execution
  record;
- a valid deterministic execution-result digest.

The generic proof-claim schema does not contain a source-digest field. Therefore
the source digest is supplied explicitly in the binding and checked against the
execution record; it is not inferred from unrelated claim metadata.

## Append-only history

`append_execution` returns a new immutable registry. It does not modify the
input registry or the proof registry. Repeated runs for the same candidate are
retained in append order. An identical candidate/result pair is rejected as a
duplicate; distinct attempts remain visible, including failures and timeouts.

`executions_for_candidate` retrieves the complete history for one candidate.
`to_dict` exports deterministic JSON-compatible data with schema version 1.0.

## Integrity and acceptance boundary

Registry validation recomputes each result digest and verifies the evidence ID,
candidate identity, problem identity, statement digest, source digest, allowed
execution status, and `proof_validity=NOT_VERIFIED`.

No execution status promotes a claim. A successful process exit remains
execution evidence only. The registry does not prove that a theorem is true,
that a Lean file faithfully encodes the original problem, or that the runner
was trustworthy. Independent verification, Lean axiom audit, semantic review,
and formal acceptance remain separate milestones.

## Test

```bash
python -m unittest discover -s tests -p test_execution_evidence_registry.py -v
```
