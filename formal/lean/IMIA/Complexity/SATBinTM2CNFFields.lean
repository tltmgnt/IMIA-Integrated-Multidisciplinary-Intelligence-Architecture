import Mathlib
import IMIA.Complexity.CNFDecoder

/-
# W27.75 — Gate B3c: explicit SAT_bin CNF field parsing

This layer makes the canonical formula fields explicit: unary variable count,
unary clause count, then exactly the declared number of bounded CNF clauses.
The parser returns the unconsumed suffix so callers can distinguish a valid
field parse from a complete-input parse. The complete parser rejects trailing
bits, matching decodeCNFFormula.

This is a semantic parsing contract. It is not yet a TM2 implementation,
machine-simulation proof, runtime bound, or polynomial-time verifier witness.
-/

namespace IMIA.Complexity

/-- The first formula field: a unary variable count and its remaining suffix. -/
def decodeSATBinVariableHeader (bits : List Bool) :
    Option (Nat × List Bool) :=
  decodeUnaryNat bits

/-- The second formula field: a unary clause count and its remaining payload. -/
def decodeSATBinClauseHeader (bits : List Bool) :
    Option (Nat × List Bool) :=
  decodeUnaryNat bits

/-- The clause payload: exactly the declared number of clauses, with every
literal index checked against the declared variable count. -/
def decodeSATBinClausePayload (variableCount clauseCount : Nat)
    (bits : List Bool) : Option (List CNFClause × List Bool) :=
  decodeCNFClauses variableCount clauseCount bits

/-- Parsed fields and the suffix not consumed by the declared CNF structure. -/
structure SATBinCNFFields where
  variableCount : Nat
  clauseCount : Nat
  clauses : List CNFClause
  suffix : List Bool
  deriving DecidableEq, Repr

/-- Parse the two unary headers and the bounded clause payload. This function
intentionally preserves the suffix; it does not silently discard trailing
input or conflate a field parse with complete-formula acceptance. -/
def decodeSATBinCNFFields (bits : List Bool) :
    Option SATBinCNFFields :=
  match decodeSATBinVariableHeader bits with
  | none => none
  | some (variableCount, afterVariableHeader) =>
      match decodeSATBinClauseHeader afterVariableHeader with
      | none => none
      | some (clauseCount, clausePayload) =>
          match decodeSATBinClausePayload variableCount clauseCount clausePayload with
          | none => none
          | some (clauses, suffix) =>
              some {
                variableCount := variableCount
                clauseCount := clauseCount
                clauses := clauses
                suffix := suffix
              }

/-- Complete CNF parsing accepts only when the field parser consumes every
input bit. -/
def decodeSATBinCNFFormula (bits : List Bool) : Option CNFFormula :=
  match decodeSATBinCNFFields bits with
  | none => none
  | some fields =>
      match fields.suffix with
      | [] =>
          some {
            variableCount := fields.variableCount
            clauses := fields.clauses
          }
      | _ :: _ => none

/-- The explicit field parser preserves the established canonical decoder's
semantics, including rejection of malformed fields and trailing bits. -/
theorem decodeSATBinCNFFormula_eq_decodeCNFFormula (bits : List Bool) :
    decodeSATBinCNFFormula bits = decodeCNFFormula bits := by
  unfold decodeSATBinCNFFormula decodeSATBinCNFFields
    decodeSATBinVariableHeader decodeSATBinClauseHeader
    decodeSATBinClausePayload decodeCNFFormula
  cases h₁ : decodeUnaryNat bits with
  | none => simp_all
  | some first =>
      rcases first with ⟨variableCount, afterVariableHeader⟩
      cases h₂ : decodeUnaryNat afterVariableHeader with
      | none => simp_all
      | some second =>
          rcases second with ⟨clauseCount, clausePayload⟩
          cases h₃ : decodeCNFClauses variableCount clauseCount clausePayload with
          | none => simp_all
          | some parsed =>
              rcases parsed with ⟨clauses, suffix⟩
              cases suffix with
              | nil => simp_all
              | cons bit rest => simp_all

/-- A valid empty formula has two zero-length unary headers and no suffix. -/
theorem decodeSATBinCNFFields_empty :
    decodeSATBinCNFFields [false, false] =
      some {
        variableCount := 0
        clauseCount := 0
        clauses := []
        suffix := []
      } := by
  rfl

/-- A single empty clause is represented by a zero variable header, one
clause header, and a zero-literal clause header. -/
theorem decodeSATBinCNFFields_single_empty_clause :
    decodeSATBinCNFFields [false, true, false, false] =
      some {
        variableCount := 0
        clauseCount := 1
        clauses := [[]]
        suffix := []
      } := by
  rfl

/-- The field parser rejects a missing variable-header delimiter. -/
theorem decodeSATBinCNFFields_rejects_truncated_variable_header :
    decodeSATBinCNFFields [true] = none := by
  rfl

/-- The field parser rejects a missing clause-header delimiter. -/
theorem decodeSATBinCNFFields_rejects_truncated_clause_header :
    decodeSATBinCNFFields [false, true] = none := by
  rfl

/-- The field parser rejects a missing literal polarity bit. -/
theorem decodeSATBinCNFFields_rejects_truncated_literal :
    decodeSATBinCNFFields [true, false, true, false, true, false, false] = none := by
  rfl

/-- A literal whose variable index is outside the declared range is rejected. -/
theorem decodeSATBinCNFFields_rejects_out_of_range_literal :
    decodeSATBinCNFFields [false, true, false, true, false, true, false, true] = none := by
  rfl

/-- Field parsing exposes trailing bits rather than treating them as part of
the parsed CNF structure. -/
theorem decodeSATBinCNFFields_preserves_suffix :
    decodeSATBinCNFFields [false, false, true] =
      some {
        variableCount := 0
        clauseCount := 0
        clauses := []
        suffix := [true]
      } := by
  rfl

/-- Complete-formula parsing rejects the same trailing-bit case. -/
theorem decodeSATBinCNFFormula_rejects_trailing_bit :
    decodeSATBinCNFFormula [false, false, true] = none := by
  rfl

end IMIA.Complexity
