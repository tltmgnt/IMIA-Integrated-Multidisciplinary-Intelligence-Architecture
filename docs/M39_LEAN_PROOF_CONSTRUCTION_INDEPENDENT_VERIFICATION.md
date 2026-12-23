# IMIA Milestone 39 — Autonomous Proof Construction, Lean Formalization & Independent Verification Ω

## Purpose
M39 adds execution-backed Lean proof-candidate compilation and replay evidence on top of M38 proof obligations. It reuses the repository's existing `imia.lean_runner.run_lean` interface and the formal project pinned to Lean 4.37.1.

## Execution record
Each run retains hypothesis and artifact identifiers; theorem name and statement; explicit assumptions; deterministic statement and assumption digests; exact theorem-prefix, candidate, and composed-source SHA-256 values; declared Lean and Mathlib versions; execution, verifier, and environment identifiers; process return code, stdout, stderr, and timeout state.

The Lean runner invokes the caller-selected executable. This module is not a sandbox. Use trusted proof source in a controlled runner environment.

## Outcomes
- `FORMAL_CHECK_PASSED`: Lean returned zero for the exact composed source.
- `FORMAL_CHECK_FAILED`: Lean returned a nonzero exit code.
- `FORMAL_CHECK_TIMED_OUT`: the process exceeded its timeout.

A successful compiler/kernel check establishes only that Lean accepted the encoded declaration under the invoked environment. It does not establish that the encoding faithfully represents a scientific conjecture, that all intended assumptions were captured, or that the theorem resolves a Millennium Prize Problem.

## Independent replay
A second Lean execution can be compared against the original. It requires distinct execution and verifier IDs and binds exact source, theorem statement, assumptions, and declared toolchain metadata. A matching replay is labeled `REPLAY_MATCHED_REVIEW_REQUIRED`; it is not an independent mathematical review. Environment identifiers are retained but not authenticated here.

## Acceptance boundary
M39 never sets `theorem_verified=true`, never changes claim registry state, and never automatically accepts a theorem. Human review of definitions, theorem correspondence, assumptions, axioms, imports, dependencies, and proof completeness remains required. Formal check, replay, and scientific claim acceptance are separate gates.

## Tests and CI
Tests exercise success, failure, timeout, statement mismatch, assumption mismatch, source mismatch, toolchain mismatch, and replay identity rules using controlled runner outputs. The existing `real-lean.yml` workflow runs real Lean replay tests for pull requests targeting `main`; this stacked feature branch may not trigger that workflow before integration.
