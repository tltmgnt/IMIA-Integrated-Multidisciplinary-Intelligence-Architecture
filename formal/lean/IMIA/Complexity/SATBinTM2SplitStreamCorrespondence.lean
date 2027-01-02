import Mathlib
import IMIA.Complexity.SATBinTM2ClauseReconstruction
import IMIA.Complexity.CNFDecoderRoundTrip

/-!
# W27.82 — Gate B3b.10: canonical correspondence for split SAT_bin streams

The payload scanner retains clause-count headers and literal records on
separate stacks. This module defines the stream-order projections of a
canonical clause list and proves that semantic reconstruction recovers that
list exactly. It also exposes the exact well-formedness premise needed for
the variable-range check.

This is a representation-level theorem. It does not yet prove that a
particular FinTM2 execution reaches these streams or that its stack reversal
and initialisation invariants hold.
-/

namespace IMIA.Complexity

/-- Concatenate the unary literal-count headers of the clauses. -/
def satBinClauseHeaderStream (clauses : List CNFClause) : List Bool :=
  clauses.flatMap (fun clause => encodeUnaryNat clause.length)

/-- Concatenate literal encodings, omitting clause-count headers. -/
def satBinLiteralStream (clauses : List CNFClause) : List Bool :=
  clauses.flatMap (fun clause => clause.flatMap encodeCNFLiteral)

/-- Reconstructing the canonical split streams returns the original
ordered clause list, leaving neither header nor literal suffix. -/
theorem decodeSATBinRetainedClauses_encode_split
    (clauses : List CNFClause) :
    decodeSATBinRetainedClauses clauses.length
      (satBinClauseHeaderStream clauses)
      (satBinLiteralStream clauses) =
      some {
        clauses := clauses
        headerSuffix := []
        literalSuffix := []
      } := by
  induction clauses with
  | nil => rfl
  | cons clause rest ih =>
      simp only [satBinClauseHeaderStream, satBinLiteralStream,
        List.flatMap_cons, List.length_cons]
      simp only [decodeSATBinRetainedClauses]
      rw [decodeUnaryNat_encodeUnaryNat_append]
      rw [decodeCNFLiterals_encode_append]
      simpa [satBinClauseHeaderStream, satBinLiteralStream,
        List.flatMap_cons] using ih

/-- If every literal index is within the declared variable range, the
complete split-stream decoder accepts and returns the original clauses. -/
theorem decodeSATBinRetainedCNF_encode_split
    (variableCount : Nat) (clauses : List CNFClause)
    (hwell : ∀ clause ∈ clauses, ∀ literal ∈ clause,
      literal.variableIndex < variableCount) :
    decodeSATBinRetainedCNF variableCount clauses.length
      (satBinClauseHeaderStream clauses)
      (satBinLiteralStream clauses) = some clauses := by
  have hbounds : clauses.all (fun clause =>
      clause.all (fun literal =>
        decide (literal.variableIndex < variableCount))) = true := by
    apply List.all_eq_true.mpr
    intro clause hclause
    apply List.all_eq_true.mpr
    intro literal hliteral
    simp [hwell clause hclause literal hliteral]
  simp [decodeSATBinRetainedCNF, decodeSATBinRetainedClauses_encode_split, hbounds]

/-- A one-clause split-stream example agrees with the canonical clause
encoding: the header stream contains only the clause count and the literal
stream contains only its literal records. -/
theorem satBinSplitStream_single_literal_fixture :
    satBinClauseHeaderStream
      [[{ variableIndex := 1, positive := false }]] = [true, false] ∧
    satBinLiteralStream
      [[{ variableIndex := 1, positive := false }]] =
        [true, false, false] := by
  rfl

end IMIA.Complexity
