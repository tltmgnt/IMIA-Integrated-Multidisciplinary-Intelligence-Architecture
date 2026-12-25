# W27.56 — Total unary-prefix decoder

## Implemented

Adds a total decoder for the unary natural-number prefix used by the W27.55
CNF serialization:

- decodeUnaryNatAux scans a finite Boolean list until the first false delimiter.
- decodeUnaryNat starts the scan at count zero.
- A list ending before a delimiter returns none.
- Successful decoding returns both the natural number and the exact unconsumed suffix.

## Lean obligations

- Empty input is rejected.
- Every canonical encoding encodeUnaryNat n decodes to some (n, []).
- The canonical unary encoder is injective.
- A successful parse is shown to have the exact prefix form, preserving all trailing bits.

## Scope and next dependency

This milestone parses only the primitive unary length prefix. It does not yet
parse literals, clauses, or formulas, and does not yet prove full CNF
serialization round-trip, a serialized-size polynomial bound, a concrete
TM2 implementation, or a polynomial runtime theorem. The unary representation
remains intentionally transparent rather than size-optimal. No bounded
computation is accepted as proof; no P vs NP conclusion is claimed.
