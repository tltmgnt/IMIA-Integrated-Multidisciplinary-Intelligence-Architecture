# W27.57 — Rust CNF executable companion

## Objective

Add a runnable Rust implementation alongside the Lean CNF serialization and
assignment-certificate model. Rust supplies practical parsing and execution;
Lean remains the source of machine-checked mathematical statements.

## Implemented surface

Crate: `rust/imia-cnf`

- Unary natural encoding and total unary-prefix decoding.
- Literal, clause, and formula encoders matching the Lean serialization order.
- Prefix decoders for literals, clauses, and formulas; suffixes are preserved.
- Exact formula decoding rejects trailing bits.
- Formula evaluation, well-formedness checking, and exact-length assignment
  certificate verification.
- Unit tests for canonical round trips, malformed/truncated input, empty
  formula/empty clause semantics, and assignment acceptance/rejection.
- Dedicated GitHub Actions workflow for formatting, tests, and Clippy.

## Formal correspondence

The Rust bit format mirrors the definitions in:
- `IMIA/Complexity/CNFSerialization.lean`
- `IMIA/Complexity/CNFCertificate.lean`
- `IMIA/Complexity/CNFUnaryDecoder.lean`

The intended correspondence is definition-level and testable. It is not yet a
machine-checked refinement theorem connecting Rust execution to Lean semantics.
A later bridge should define a shared fixture format and prove or independently
check encoder/decoder agreement against Lean-generated vectors.

## Explicit non-claims

- Rust tests do not prove the Lean theorems.
- The implementation does not establish a polynomial-time Turing-machine bound.
- Unary encoding is not asserted to be size-optimal.
- This work does not prove SAT NP-completeness anew and does not resolve P vs NP.
- Parser resource limits and adversarial-input benchmarking remain future work.

## Acceptance criteria

1. Rust formatting check passes.
2. All crate tests pass.
3. Clippy passes with warnings denied.
4. Exact-head CI is green.
5. No mathematical proof state is upgraded solely because Rust CI passes.
