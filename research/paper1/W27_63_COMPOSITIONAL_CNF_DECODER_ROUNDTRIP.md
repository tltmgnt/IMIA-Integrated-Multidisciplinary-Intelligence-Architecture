# W27.63 — Compositional CNF decoder round-trip lemmas

## Objective

Establish kernel-checked parser laws for the canonical CNF bitstring format,
retaining the unconsumed suffix at each boundary so that parser stages can
be composed without assuming that a component consumes the entire input.

## Added formal results

- `decodeUnaryNatAux_encodeUnaryNat_append`: unary decoding recovers the
  encoded natural and preserves an arbitrary suffix.
- `decodeUnaryNat_encodeUnaryNat_append`: top-level unary decoder law.
- `decodeCNFLiteral_encode_append`: literal decoder consumes precisely
  one encoded literal and preserves the suffix.
- `decodeCNFLiterals_encode_append`: counted literal-list decoder
  consumes the canonical list payload.
- `decodeCNFClause_encode_append`: clause decoder consumes its unary
  count prefix and encoded literal payload.

The new module is registered in the aggregate Lean target
(`IMIA.Complexity.CNFDecoderRoundTrip`).

## Assurance boundary

These are formal component-level results, not yet a theorem for complete
CNF formulas. The remaining composition must prove that the counted clause
decoder accepts every clause whose literal indices are below the declared
variable count, then establish:

`CNFWellFormed f -> decodeCNFFormula (encodeCNFFormula f) = some f`.

The well-formedness premise is required by design: the formula decoder
rejects out-of-range literal indices. No unrestricted round-trip theorem
is claimed. No semantic-preservation theorem or Rust implementation
refinement theorem is claimed by this increment.

## Verification

The result is accepted only when the exact PR head passes the real Lean
build, aggregate formal target, Rust fixture bridge, and ResearchOS
assurance workflows. Rust tests and Lean kernel proofs remain separate
evidence classes.
