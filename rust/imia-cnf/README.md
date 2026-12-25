# IMIA CNF Rust companion

This crate is an executable companion to the Lean CNF model in
`formal/lean/IMIA/Complexity`.

## Scope

- Unary natural prefix encoding and total prefix decoding.
- Literal, clause, and formula serialization matching the Lean definitions.
- Prefix decoders that preserve unconsumed suffixes.
- Exact formula decoding that rejects trailing bits.
- CNF evaluation, structural well-formedness, and assignment-certificate checking.
- Unit tests for round trips, truncation, malformed inputs, empty clauses/formulas,
  and assignment correctness.

## Run

```sh
cargo fmt --check
cargo test --manifest-path rust/imia-cnf/Cargo.toml
cargo clippy --manifest-path rust/imia-cnf/Cargo.toml --all-targets -- -D warnings
```

The Rust implementation is not a substitute for Lean proofs. A passing Rust test
suite is executable evidence, not a proof of universal correctness or a polynomial
runtime theorem. The current unary encoding is intentionally simple and is not
claimed to be size-optimal.
