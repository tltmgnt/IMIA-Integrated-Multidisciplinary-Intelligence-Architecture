# Milestone 151 — Formal statement ingestion and Lean conformance

## Purpose

Register exact, versioned mathematical statements with source provenance and compare Lean declaration metadata against a selected statement version. This closes a gap in Milestone 150: a provenance digest alone does not specify the actual statement text, its assumptions, or the formal declaration intended to represent it.

## Components

- `src/imia/formal_statement_registry.py`
- `tests/test_formal_statement_registry.py`

## Workflow

1. Register the problem ID, stable statement ID, source reference, exact source bytes, exact statement text, assumptions, and scope.
2. The registry computes SHA-256 digests and assigns monotonically increasing versions. A new version supersedes the previous active version without erasing its record.
3. Supply a Lean declaration binding with the exact problem/statement/version identity, registered statement digest, declaration name, source bytes/digest, declared assumptions, and coverage.
4. The conformance assessment checks identity, statement digest, assumption equality, source digest, and a conservative declaration-name presence check.
5. Optionally bind an existing `ProofSearchExecution` record to the exact statement and source digests. A matching successful runner record is labeled `KERNEL_EXECUTION_RECORDED`, not proof accepted.

## Status meanings

- `NOT_FORMALIZED`: no formal artifact supplied.
- `PARTIAL`: some formal work exists; readiness remains blocked.
- `COMPLETE`: submitter asserts coverage is complete; conformance checks still apply.
- `METADATA_CONFORMANT`: declared metadata and source-text checks match.
- `KERNEL_EXECUTION_RECORDED`: caller-supplied execution record matches and reports success.
- Mismatch and blocked states preserve the reason for non-advancement.

## Safety and limitations

- The source-text declaration check is not a Lean parser, elaborator, or semantic equivalence checker.
- Natural-language statement text and Lean syntax are not proven equivalent by matching a digest field. The binding is an explicit, auditable declaration by the submitter.
- `ProofSearchExecution` is caller-supplied evidence. This module does not execute Lean, authenticate the runner, verify its binary/toolchain, or independently validate the execution digest.
- A zero exit code or `KERNEL_EXECUTION_RECORDED` is not independently certified kernel evidence.
- No theorem is proved, no Millennium Problem status is changed, and `proof_validity` remains `NOT_VERIFIED`.
- Poincare remains the solved historical positive-control adapter; the registry does not reopen or relabel it.

## Tests

Run:

```bash
python -m pytest tests/test_formal_statement_registry.py
```

The tests use synthetic statement/source/execution records. They validate registry and binding invariants, not mathematical truth or Lean kernel correctness.

## Next work

Milestone 152 should create a problem-specific benchmark corpus whose cases reference immutable statement IDs and versions, with explicit hypotheses, expected formalization coverage, and provenance.
