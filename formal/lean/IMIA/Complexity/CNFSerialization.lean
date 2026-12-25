import Mathlib
import IMIA.Complexity.CNFCertificate

/-!
# W27.55: length-delimited binary serialization for finite CNF syntax

This module defines an unambiguous prefix-length serialization and proves
exact component-length identities. A total decoder and a parser round-trip
theorem are intentionally separate obligations.
-/

namespace IMIA.Complexity

/-- Unary self-delimiting encoding of a natural number:
n true bits followed by one false delimiter. -/
def encodeUnaryNat (n : Nat) : List Bool :=
  List.replicate n true ++ [false]

/-- Serialize a literal as its unary variable index followed by polarity. -/
def encodeCNFLiteral (literal : CNFLiteral) : List Bool :=
  encodeUnaryNat literal.variableIndex ++ [literal.positive]

/-- Serialize a clause with a unary literal-count prefix, followed by
its literal encodings. -/
def encodeCNFClause (clause : CNFClause) : List Bool :=
  encodeUnaryNat clause.length ++ clause.flatMap encodeCNFLiteral

/-- Serialize a formula with unary variable-count and clause-count
prefixes, followed by the encoded clauses. -/
def encodeCNFFormula (formula : CNFFormula) : List Bool :=
  encodeUnaryNat formula.variableCount ++
    encodeUnaryNat formula.clauses.length ++
    formula.clauses.flatMap encodeCNFClause

/-- Unary natural encoding has exactly n+1 bits. -/
theorem length_encodeUnaryNat (n : Nat) :
    (encodeUnaryNat n).length = n + 1 := by
  simp [encodeUnaryNat]

/-- A literal encoding has exactly index+2 bits. -/
theorem length_encodeCNFLiteral (literal : CNFLiteral) :
    (encodeCNFLiteral literal).length = literal.variableIndex + 2 := by
  simp [encodeCNFLiteral, encodeUnaryNat]

/-- Clause encoding length is its unary count prefix plus all
literal-encoding lengths. -/
theorem length_encodeCNFClause (clause : CNFClause) :
    (encodeCNFClause clause).length =
      clause.length + 1 + (clause.flatMap encodeCNFLiteral).length := by
  simp [encodeCNFClause, encodeUnaryNat]
  all_goals omega
  omega

/-- Formula encoding length is the two unary headers plus the encoded
clause payload. -/
theorem length_encodeCNFFormula (formula : CNFFormula) :
    (encodeCNFFormula formula).length =
      formula.variableCount + 1 +
        (formula.clauses.length + 1) +
        (formula.clauses.flatMap encodeCNFClause).length := by
  simp [encodeCNFFormula, encodeUnaryNat]
  omega

/-- Every serialized formula contains at least its two delimiter/header
bits, independently of the payload. -/
theorem encodeCNFFormula_length_lower_bound (formula : CNFFormula) :
    formula.variableCount + formula.clauses.length + 2 ≤
      (encodeCNFFormula formula).length := by
  rw [length_encodeCNFFormula]
  have hpayload : 0 ≤
      (formula.clauses.flatMap encodeCNFClause).length := Nat.zero_le _
  omega

end IMIA.Complexity
