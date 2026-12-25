# W27.54 — Concrete CNF assignment certificate checker

## Implemented definitions

- `CNFLiteral`: a variable index and polarity.
- `CNFClause`: a finite list of literals.
- `CNFFormula`: a declared variable count and finite clause list.
- `evalCNFLiteral`, `evalCNFClause`, `evalCNF`: executable Boolean semantics.
- `CNFWellFormed`: all literal indices lie below the declared variable count.
- `CNFSatisfiable`: existence of an assignment of exactly the declared size that evaluates to true.
- `cnfAssignmentVerifier`: exact-length check followed by formula evaluation.

## Proved obligations

1. `cnfAssignmentVerifier_correct`: the Boolean checker accepts exactly when the assignment has the declared length and satisfies the formula.
2. `cnfSatisfiable_iff_exists_verified_assignment`: satisfiability is equivalent to existence of an accepted finite assignment certificate.
3. `accepted_assignment_length_le_structural_size`: accepted assignment length is bounded by a structural size measure.
4. `literal_index_lt_assignment_length`: for well-formed formulas, every literal lookup in an accepted assignment is in range.

## Deliberate scope boundary

This module formalizes the finite formula representation and the assignment-checking logic. It does **not** yet provide:

- a parser from arbitrary binary strings into this CNF representation;
- a canonical serialized encoding with a proved size bound;
- a concrete `TM2ComputableInPolyTime` machine implementing the checker;
- a proof that the checker has polynomial running time under the repository's machine-cost semantics;
- a `BinaryNPVerifier` instance for the encoded SAT language.

Those are explicit next obligations. The structural-size bound is not silently substituted for encoded bitstring length or machine runtime. No bounded computation is accepted as proof. This result does not prove SAT NP-completeness or resolve P vs NP.
