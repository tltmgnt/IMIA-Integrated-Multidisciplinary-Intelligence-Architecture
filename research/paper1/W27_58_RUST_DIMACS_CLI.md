# W27.58 — Rust-native DIMACS CNF verifier

## Objective

Promote Rust from a library companion to the first executable IMIA SAT/CNF
verification path. Rust owns parsing and certificate execution; Lean remains
the formal specification and proof layer.

## Included

- Line-aware DIMACS parser: comments, one problem header, multiline clauses,
  empty clauses, and exact clause-count validation.
- Fail-closed handling for malformed tokens, out-of-range literals, missing
  terminators, duplicate headers, and clause-count mismatches.
- Exact signed assignment parsing; every declared variable must occur once.
- CLI: cargo run --manifest-path rust/imia-cnf/Cargo.toml -- verify input.cnf --assignment 1,-2,3
- Exit codes: 0 accepted, 1 assignment rejected, 2 usage or input error.
- Unit tests for parser and verifier behavior.

## Rust-first direction

This is the first vertical slice of a Rust-first executable stack. Subsequent
milestones should move runtime parsing, certificate verification, evidence/event
records, orchestration, and performance-sensitive services into Rust modules
or crates. Existing Python interfaces remain compatibility adapters until each
replacement has parity tests and an explicit migration gate. Lean remains the
proof assistant; Rust does not replace it.

## Assurance boundary

Tests establish tested executable behavior only. They do not prove parser
correctness for all inputs, polynomial-time Turing-machine bounds, Lean-to-Rust
refinement, SAT NP-completeness, or P vs NP. Finite test coverage is diagnostic,
never mathematical proof.
