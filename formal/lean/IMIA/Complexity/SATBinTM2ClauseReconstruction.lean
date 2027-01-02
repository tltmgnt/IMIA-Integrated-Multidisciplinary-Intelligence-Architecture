import Mathlib
import IMIA.Complexity.CNFDecoder

/-!
# W27.81 — Gate B3b.9: reconstruction of retained SAT_bin clause records

The TM2 payload scanner stores clause literal-count headers and literal
records on separate stacks. Since each push prepends, both stacks are in
reverse stream order. This module reverses neither implicitly nor silently:
callers supply the restored stream order, and this decoder reconstructs
exactly the declared number of clauses from the two streams.

This is a semantic reconstruction layer. It is not yet a TM2 execution
subroutine or a proof that the scanner's concrete stacks satisfy the
reconstruction preconditions.
-/

namespace IMIA.Complexity

/-- Parsed clauses together with any unconsumed suffixes on the two
independently retained streams. -/
structure SATBinRetainedClauseParse where
  clauses : List CNFClause
  headerSuffix : List Bool
  literalSuffix : List Bool
  deriving DecidableEq, Repr

/-- Reconstruct exactly the declared number of clauses. Each header stream
entry is a unary literal count; the corresponding number of literal records
is decoded from the independent literal stream. -/
def decodeSATBinRetainedClauses :
    Nat → List Bool → List Bool → Option SATBinRetainedClauseParse
  | 0, headers, literals =>
      some {
        clauses := []
        headerSuffix := headers
        literalSuffix := literals
      }
  | count + 1, headers, literals =>
      match decodeUnaryNat headers with
      | none => none
      | some (literalCount, headerRest) =>
          match decodeCNFLiterals literalCount literals with
          | none => none
          | some (clause, literalRest) =>
              match decodeSATBinRetainedClauses count headerRest literalRest with
              | none => none
              | some parsed =>
                  some {
                    clauses := clause :: parsed.clauses
                    headerSuffix := parsed.headerSuffix
                    literalSuffix := parsed.literalSuffix
                  }

/-- Complete reconstruction requires both retained streams to be consumed
exactly. This rejects missing headers, missing literal records, and extras. -/
def decodeSATBinRetainedCNF (variableCount clauseCount : Nat)
    (headers literals : List Bool) : Option (List CNFClause) :=
  match decodeSATBinRetainedClauses clauseCount headers literals with
  | none => none
  | some parsed =>
      if parsed.headerSuffix.isEmpty && parsed.literalSuffix.isEmpty &&
          parsed.clauses.all (fun clause =>
            clause.all (fun literal =>
              decide (literal.variableIndex < variableCount))) then
        some parsed.clauses
      else
        none

/-- No declared clauses reconstructs the empty clause list without
consuming either retained stream. -/
theorem decodeSATBinRetainedClauses_zero (headers literals : List Bool) :
    decodeSATBinRetainedClauses 0 headers literals =
      some {
        clauses := []
        headerSuffix := headers
        literalSuffix := literals
      } := by
  rfl

/-- One zero-literal clause is reconstructed from its unary zero header. -/
theorem decodeSATBinRetainedCNF_one_empty_clause :
    decodeSATBinRetainedCNF 0 1 [false] [] = some [[]] := by
  rfl

/-- Two clause headers segment the literal stream according to their
individual unary counts, preserving clause order and literal polarity. -/
theorem decodeSATBinRetainedCNF_two_clauses :
    decodeSATBinRetainedCNF 2 2
      [true, false, true, false]
      [false, true, true, false, false] =
      some [[{ variableIndex := 0, positive := true }],
            [{ variableIndex := 1, positive := false }]] := by
  rfl

/-- A missing clause-count delimiter is rejected. -/
theorem decodeSATBinRetainedCNF_rejects_truncated_header :
    decodeSATBinRetainedCNF 1 1 [true] [] = none := by
  rfl

/-- A missing literal polarity bit is rejected. -/
theorem decodeSATBinRetainedCNF_rejects_truncated_literal :
    decodeSATBinRetainedCNF 1 1 [true, false] [false] = none := by
  rfl

/-- An extra clause header is rejected rather than ignored. -/
theorem decodeSATBinRetainedCNF_rejects_extra_header :
    decodeSATBinRetainedCNF 1 1 [false, false] [] = none := by
  rfl

/-- An extra literal record is rejected rather than attached to an
undeclared clause. -/
theorem decodeSATBinRetainedCNF_rejects_extra_literal :
    decodeSATBinRetainedCNF 1 0 [] [false, true] = none := by
  rfl

/-- A reconstructed literal outside the declared variable range is rejected. -/
theorem decodeSATBinRetainedCNF_rejects_out_of_range_literal :
    decodeSATBinRetainedCNF 1 1 [true, false] [true, false, true] = none := by
  rfl

end IMIA.Complexity
