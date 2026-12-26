# W27.65 — Complete well-formed CNF formula encode/decode round trip

## Objective

Close the parser-composition chain from canonical unary headers through
literal, clause, and counted clause-list decoding to a complete CNF formula.

## Formal result

Adds `decodeCNFFormula_encodeCNFFormula`:

```lean
theorem decodeCNFFormula_encodeCNFFormula
    (formula : CNFFormula)
    (hwell : CNFWellFormed formula) :
    decodeCNFFormula (encodeCNFFormula formula) = some formula
```

The proof composes the two suffix-preserving unary-header theorems with
W27.64's counted clause-list theorem. The `CNFWellFormed` premise discharges
the decoder's deliberate variable-index range guard.

## Assurance boundary

This is a kernel-checked round-trip theorem for canonical encodings of
well-formed formulas. It does not by itself prove:
- semantic preservation for arbitrary bitstrings accepted by the decoder;
- completeness/surjectivity of the decoder over all bitstrings;
- universal refinement of the Rust parser by the Lean parser;
- complexity bounds for parsing or certificate verification.

Those remain separate obligations and must not be inferred from this theorem.

## Verification

Acceptance requires exact-head real Lean compilation, aggregate formal build,
Rust fixture bridge, and ResearchOS assurance checks. Rust tests and Lean
kernel proofs remain distinct evidence classes.
