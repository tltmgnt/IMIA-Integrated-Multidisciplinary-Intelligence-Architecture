# Milestone 145 — Formal proof integrity and acceptance gate

## Scope

The gate joins a validated Milestone 144 certificate to the proof registry's
formal-check and theorem-to-claim traceability records. It returns a read-only
assessment and never changes claim, assumption, or verification state.

## Required formal-check record

A matching `FormalCheckEvidence` must have status
`FORMAL_CHECK_PASSED`, the certificate's exact artifact digest, claim ID and
theorem name. Its record must bind:
- `certificate_sha256`
- `execution_result_sha256`
- `statement_sha256`
- `source_sha256`

It must additionally attest `axiom_audit_complete`,
`reachable_obligations_audited`, and `dependency_graph_complete` as true,
declare an empty `unresolved_dependencies` list, and enumerate
`audited_axioms`. Axioms outside the explicit allowlist block the gate.

## Traceability and assumptions

An approved theorem-to-claim review must bind the same claim, formal-check ID,
and artifact digest, with statement_match=true and non-empty reviewer,
review-record ID, and rationale. The review must account for every assumption
in the registry. Challenged or rejected assumptions block readiness.

## Dependency integrity

The gate rejects dependency cycles and any formal record that reports
unresolved dependencies. This is conservative: the formal-check producer is
responsible for supplying a complete reachable-obligation audit and truthful
dependency inventory.

## Decision semantics

- `BLOCKED`: one or more required integrity conditions are missing or fail.
- `ELIGIBLE_FOR_FINAL_REVIEW`: configured evidence checks pass; an independent
  human/formal review and any required publication/acceptance process remain.

Every assessment retains `proof_validity=NOT_VERIFIED` and
`claim_state_mutated=false`. It does not establish a theorem's truth, validate
the soundness of an external checker, authenticate reviewer identity, or claim
a Millennium Prize Problem has been solved.

## Tests

```bash
python -m unittest discover -s tests -p test_proof_integrity_gate.py -v
```

Tests use synthetic records. They do not run Lean or independently prove a
mathematical theorem.
