# W27.66 — Executable canonical SAT_bin verifier in Rust

## Objective

Provide the first Rust-native executable implementation of the concrete
`SAT_bin` verifier introduced in Gate B2. The canonical input is the Lean
`List Bool` CNF serialization, not DIMACS text.

## Implementation

`rust/imia-cnf::verify_sat_bin(bits, assignment)`:

1. Parses exactly one canonical CNF formula.
2. Rejects missing unary delimiters, truncated payloads, trailing bits, and
   out-of-range variable indices.
3. Requires the assignment length to equal the declared variable count.
4. Evaluates every clause and accepts exactly when all clauses are true.

The implementation reuses the existing well-formed decoder and assignment
checker. New tests cover satisfying and rejecting assignments, wrong
certificate lengths, malformed encodings, non-canonical trailing bits,
out-of-range indices, the empty formula, and the empty clause.

## Complexity analysis (algorithmic, not TM2)

The parser consumes a self-delimiting representation whose unary counts and
literal payloads are bounded by the input bit length. Its loops traverse
declared clauses/literals, and each decoded component consumes a disjoint
prefix of the remaining slice. Assignment checking traverses the finite
assignment and literal occurrences. This supports a linear-time analysis
for a carefully specified RAM/vector cost model, subject to explicit
assumptions about allocation and indexing costs.

That analysis is **not** a Mathlib `TM2ComputableInPolyTime` witness.
The Lean TM2 structure requires an explicit finite stack machine, program
labels, state space, transition program, and a proof that the machine outputs
the function within a polynomial number of TM2 steps. Rust tests and Rust
runtime measurements cannot discharge that formal obligation.

## Remaining Gate B3 obligations

- Define a concrete finite TM2 program for parsing the unary headers,
  clause counts, literal indices, polarity bits, and assignment.
- Prove the TM2 program simulates the parser and Boolean checker on every
  encoded pair, including malformed inputs.
- Derive a uniform polynomial step bound in the complete encoded
  `(instance, certificate)` input length.
- Instantiate `BinaryNPVerifier SAT_bin` with the exact correctness,
  certificate-size, and TM2 polynomial-time fields.
- Keep the Rust implementation linked by differential fixtures, without
  treating finite fixtures as a universal refinement proof.

## Claim boundary

This milestone is executable Rust implementation evidence only. It does not
establish the Lean TM2 complexity witness, Cook–Levin, SAT NP-completeness,
or any resolution of P versus NP.
