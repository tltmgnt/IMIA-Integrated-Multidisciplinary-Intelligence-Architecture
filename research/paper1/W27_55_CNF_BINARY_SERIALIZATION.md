# W27.55 — Length-delimited CNF binary serialization

## Implemented

Adds a canonical finite-bitstring encoding for the current CNF syntax:

- Natural-number fields use unary self-delimiting encoding: n true bits followed by a false delimiter.
- A literal encodes its variable index followed by its polarity bit.
- A clause encodes its literal count followed by its literal payload.
- A formula encodes its declared variable count, clause count, and clause payload.

## Lean length theorems

- `length_encodeUnaryNat`: exactly n+1 bits.
- `length_encodeCNFLiteral`: exactly variableIndex+2 bits.
- `length_encodeCNFClause`: header length plus encoded literal payload.
- `length_encodeCNFFormula`: both header lengths plus encoded clause payload.
- `encodeCNFFormula_length_lower_bound`: formula header contributes the declared variable count, clause count, and two delimiters.

## Explicit remaining obligations

This milestone does not yet implement a total decoder, prove injectivity/round-trip, or connect the serializer to the earlier `encodeBinaryPair` and `BinaryNPVerifier`. The unary representation is intentionally simple and transparent; its size may be larger than a binary-natural encoding. No polynomial-time machine implementation or runtime theorem is claimed. No bounded computation is accepted as proof, and no P vs NP conclusion is claimed.
