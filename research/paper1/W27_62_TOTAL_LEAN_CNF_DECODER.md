# W27.62 — Total Lean CNF bitstring decoder

## Implemented parser layers

- `decodeCNFLiteral`: unary variable index plus one polarity bit.
- `decodeCNFLiterals`: exactly the declared literal count.
- `decodeCNFClause`: unary literal-count prefix and literal payload.
- `decodeCNFClauses`: exactly the declared clause count, rejecting
  out-of-range variable indices.
- `decodeCNFFormula`: two unary headers, clause payload, and exact end
  of input (trailing bits are rejected).

The recursive list parsers structurally consume the declared count, making
the parser total. Malformed or truncated inputs return `none`.

## Kernel-checked examples

The Lean module includes kernel-checked computation theorems for:
- decoding the empty formula;
- decoding a formula containing one empty clause;
- rejecting a valid encoding with an appended trailing bit;
- rejecting a truncated unary header.

## Assurance boundary

This increment establishes a total executable Lean parser and edge-case
examples. It does **not yet** establish the general theorem
`decodeCNFFormula (encodeCNFFormula f) = some f`, nor a semantic
preservation theorem for arbitrary formulas, nor a machine-checked
Rust/Lean refinement theorem. Those are the next proof obligations.

The parser rejects out-of-range variable indices. Consequently, the
round-trip theorem is expected to require a `CNFWellFormed` premise,
because the encoder can serialize a syntactically represented formula
whose literal indices exceed its declared variable count.
