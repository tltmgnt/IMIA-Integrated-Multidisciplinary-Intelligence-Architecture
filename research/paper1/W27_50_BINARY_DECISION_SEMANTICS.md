# W27.50 — Binary decision languages and polynomial-time deciders

## Formal additions

- `BinaryLanguage`: a language represented as a set of finite Boolean words.
- `encodeDecisionBit`: a canonical one-bit encoding of a Boolean answer.
- `BinaryPolynomialTimeDecider`: packages a total Boolean decision function, an exact iff correctness statement, and a Mathlib `Turing.TM2ComputableInPolyTime` witness.
- `BinaryP`: the proposition that a language admits such a decider.
- Acceptance and rejection lemmas keep machine behavior distinct from language membership.
- `binaryP_has_uniform_polynomial_bound` takes an explicit decider witness and exposes its pointwise time-bounded execution witnesses.

## Complexity semantics

The input encoding is the identity on bit strings, so the polynomial time witness is evaluated at the actual bit-string length. The output encoding is exactly one bit. The machine witness is uniform: one fixed polynomial bounds all encoded inputs.

## Scope and non-claims

This module defines a machine-based binary P interface and packages its correctness/runtime obligations. It does not prove any new language is in P, construct a nontrivial decider, prove NP membership, define certificate verification, establish a concrete universal machine, or resolve P vs NP. A user-supplied witness must still provide the actual FinTM2 and all correctness and time proofs. No bounded computation is accepted as proof.
