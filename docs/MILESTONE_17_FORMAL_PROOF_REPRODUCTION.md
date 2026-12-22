# Milestone 17 — Formal Proof & Independent Reproduction Validation Engine Ω

## Objective

Create a machine-checkable dossier validator that links explicit proof obligations,
formal-tool result records, versioned claim artifacts, and independent reproduction
records. It provides a controlled handoff to independent governance review.

## Proof-obligation contract

Each obligation has a stable ID, exact statement, and SHA-256 digest of its source.
Each formal-check record identifies the obligation, backend (Lean, Coq, or Z3),
proof artifact digest, environment digest, exit code, and reported result.

The validator checks completeness and internal consistency. It does not invoke
Lean, Coq, or Z3, inspect proof semantics, or authenticate the submitted process
record. PASS_REPORTED means only that the dossier says the tool returned PASS
with exit code zero.

## Independent reproduction contract

Each replication must identify:
- the same versioned claim artifact digest;
- a unique run ID;
- a distinct independent operator ID;
- a result digest;
- an environment digest; and
- a reported REPRODUCED outcome.

At least two independent operators and runs must report the same result digest.
This is a consistency check on submitted records, not proof of genuine independence
or external reproduction.

## State and governance

A complete dossier becomes READY_FOR_INDEPENDENT_GOVERNANCE_REVIEW, never SUPPORTED.
The module does not authorize TECT-X transitions. Scientific acceptance remains
NOT_EVALUATED until authenticated evidence and an authorized independent review
are supplied through the existing governance process.

## Scope and limitations

- No proof checker is executed by this milestone.
- No theorem is inferred or automatically proven.
- Hashes establish byte-level identity of submitted artifacts, not correctness.
- Distinct operator IDs are asserted by the caller and not identity-authenticated.
- Reproduction records do not establish causal validity or generalizability.

## Validation

Run `pytest tests/test_theory_validation.py` and the complete repository suite.
Tests cover complete dossier handoff, missing proof obligations, failed tool status,
duplicate operator identity, conflicting replication results, artifact mismatch,
minimum independence policy, and malformed input. Tests are authored; CI must run
them before merge.
