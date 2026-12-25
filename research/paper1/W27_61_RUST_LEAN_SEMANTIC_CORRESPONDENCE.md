# W27.61 — Rust/Lean CNF semantic correspondence evidence

## Contract being compared

The Rust representation and Lean model use the same finite syntax:

| Concept | Rust | Lean |
|---|---|---|
| Literal | `Literal { variable_index, positive }` | `CNFLiteral` |
| Clause | `Vec<Literal>` | `CNFClause = List CNFLiteral` |
| Formula | `Formula { variable_count, clauses }` | `CNFFormula` |
| Literal evaluation | `eval_literal` | `evalCNFLiteral` |
| Clause evaluation | `eval_clause` | `evalCNFClause` |
| Formula evaluation | `eval_formula` | `evalCNF` |
| Exact-length verifier | `verify_assignment` | `cnfAssignmentVerifier` |
| Formula bit encoding | `encode_formula` | `encodeCNFFormula` |

The intended semantic correspondence is structural: both models use the
declared variable count, index-based literals, polarity, disjunction within
clauses, conjunction across clauses, and exact assignment-length acceptance.
Both define the empty clause as false and the empty conjunction/formula as
true. Both default an out-of-range literal lookup to false, while the
well-formedness predicate separately excludes out-of-range indices.

## Existing Lean theorem evidence

In `IMIA.Complexity.CNFCertificate`, Lean proves
`cnfAssignmentVerifier_correct`: acceptance is equivalent to exact
assignment length together with `evalCNF = true`. It also proves
`cnfSatisfiable_iff_exists_verified_assignment`.

In `IMIA.Complexity.CNFUnaryDecoder`, Lean proves canonical unary decoding,
round-trip, and injectivity. In `CNFSerialization`, Lean proves serialized
component-length identities and a formula-length lower bound.

These facts are related but are not yet a theorem that the Lean bitstring
serialization decoder and the Rust decoder are mutually refining. The current
Lean serialization module defines the encoder and length properties; the
total CNF bitstring decoder is currently implemented in Rust.

## Executable finite evidence added here

The Rust integration tests exhaustively enumerate this explicit finite
domain:

- variable counts: 0, 1, and 2;
- clause counts: 0, 1, and 2;
- each clause has at most two literals;
- literal indices range over the declared variables, with both polarities;
- every assignment of each formula's declared variables is checked.

For every generated formula, tests check encode/decode round-trip,
canonical re-encoding, well-formedness, and agreement between the direct
formula evaluator and the exact-length assignment verifier. Additional tests
exercise short/long assignments, every proper truncation of a representative
encoding, and rejection of trailing bits.

The finite generator is deliberately deterministic and has no third-party
property-testing dependency. The assertions pin the expected number of
generated formulas so accidental loss of coverage fails loudly.

## Assurance boundary and next proof obligation

This PR adds finite executable evidence over the stated domain and documents
the correspondence to existing Lean definitions/theorems. It does **not**
prove a universal Rust/Lean refinement theorem, prove Rust code correct,
prove decoder totality for all inputs, or establish a complexity-class result.

A genuine end-to-end refinement theorem still requires a Lean-side total
CNF bitstring decoder (with its parse/encode round-trip and semantic
preservation theorems), followed by a mechanically checked correspondence
between that formal decoder/verifier and the executable Rust implementation.
Rust tests cannot discharge that proof obligation.
