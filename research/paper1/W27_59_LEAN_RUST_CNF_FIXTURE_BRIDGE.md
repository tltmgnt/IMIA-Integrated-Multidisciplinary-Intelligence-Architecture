# W27.59 — Lean/Rust CNF fixture bridge

## Purpose

Create a reproducible, executable cross-language check between the Lean CNF
serialization/certificate model and the Rust CNF implementation.

## Protocol

The Lean exporter formal/lean/IMIA/Complexity/CNFFixtureExport.lean emits:

- Header: IMIA-CNF-FIXTURES-V1
- One tab-separated row per fixture:
  case_name<TAB>formula_bits<TAB>assignment_bits<TAB>lean_expected
- Bit strings use 1 for true and 0 for false.
- The expected result is computed by Lean's cnfAssignmentVerifier.

The Rust command verify-lean-fixtures <path> strictly parses this protocol,
decodes each formula, requires canonical re-encoding, checks well-formedness,
and compares Rust's assignment-verifier result with Lean's expected bit.

## Coverage

Fixtures include a satisfying assignment, a rejecting assignment, an empty
formula, an empty clause, and a zero-variable-indexed unit clause. Rust tests
also cover malformed protocol rows and malformed/truncated CNF encodings.

## Assurance boundary

This is an executable differential consistency check over the committed
fixtures. It is not a formal refinement proof for all Rust executions and does
not prove parser correctness for all possible inputs, polynomial runtime, or
any complexity-theory conjecture. Lean remains the proof layer; Rust remains
the executable parser/verifier layer.
