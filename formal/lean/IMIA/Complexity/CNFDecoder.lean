import Mathlib
import IMIA.Complexity.CNFUnaryDecoder

/-!
# W27.62: total parser for the canonical CNF bitstring format

The parser consumes the self-delimiting unary headers and fixed-width
polarity bits defined by CNFSerialization. It returns none for truncated
inputs, missing polarity bits, out-of-range variable indices, or trailing
bits. Recursion is structurally bounded by the declared literal/clause
counts, so parsing is total.
-/

namespace IMIA.Complexity

/-- Decode one literal and preserve the unconsumed suffix. -/
def decodeCNFLiteral (bits : List Bool) :
    Option (CNFLiteral × List Bool) :=
  match decodeUnaryNat bits with
  | none => none
  | some (_, []) => none
  | some (variableIndex, positive :: rest) =>
      some ({ variableIndex := variableIndex, positive := positive }, rest)

/-- Decode exactly the declared number of literals. -/
def decodeCNFLiterals :
    Nat → List Bool → Option (List CNFLiteral × List Bool)
  | 0, bits => some ([], bits)
  | count + 1, bits =>
      match decodeCNFLiteral bits with
      | none => none
      | some (literal, rest) =>
          match decodeCNFLiterals count rest with
          | none => none
          | some (literals, suffix) => some (literal :: literals, suffix)

/-- Decode one clause, using its unary literal-count prefix. -/
def decodeCNFClause (bits : List Bool) :
    Option (CNFClause × List Bool) :=
  match decodeUnaryNat bits with
  | none => none
  | some (literalCount, rest) => decodeCNFLiterals literalCount rest

/-- Decode exactly the declared number of clauses and reject any literal
whose index is outside the formula's declared variable range. -/
def decodeCNFClauses :
    Nat → Nat → List Bool → Option (List CNFClause × List Bool)
  | _, 0, bits => some ([], bits)
  | variableCount, count + 1, bits =>
      match decodeCNFClause bits with
      | none => none
      | some (clause, rest) =>
          if clause.all (fun literal =>
              decide (literal.variableIndex < variableCount)) then
            match decodeCNFClauses variableCount count rest with
            | none => none
            | some (clauses, suffix) => some (clause :: clauses, suffix)
          else
            none

/-- Decode a complete CNF formula. The format is exact: no trailing bits
are accepted. All recursive parsing is bounded by the unary counts. -/
def decodeCNFFormula (bits : List Bool) : Option CNFFormula :=
  match decodeUnaryNat bits with
  | none => none
  | some (variableCount, afterVariables) =>
      match decodeUnaryNat afterVariables with
      | none => none
      | some (clauseCount, payload) =>
          match decodeCNFClauses variableCount clauseCount payload with
          | none => none
          | some (clauses, []) =>
              some ({ variableCount := variableCount, clauses := clauses })
          | some (_, _ :: _) => none

/-- The empty formula has the canonical two-delimiter encoding. -/
theorem decodeCNFFormula_empty :
    decodeCNFFormula [false, false] =
      some ({ variableCount := 0, clauses := [] } : CNFFormula) := by
  rfl

/-- The empty clause is preserved and is distinct from the empty formula. -/
theorem decodeCNFFormula_single_empty_clause :
    decodeCNFFormula [false, true, false, false] =
      some ({ variableCount := 0, clauses := [[]] } : CNFFormula) := by
  rfl

/-- A trailing bit makes an otherwise valid empty formula invalid. -/
theorem decodeCNFFormula_rejects_trailing_bit :
    decodeCNFFormula [false, false, true] = none := by
  rfl

/-- A missing variable-count delimiter is rejected. -/
theorem decodeCNFFormula_rejects_truncated_header :
    decodeCNFFormula [true] = none := by
  rfl

end IMIA.Complexity
