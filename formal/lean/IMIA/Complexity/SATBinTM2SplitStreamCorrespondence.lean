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
      change decodeSATBinRetainedClauses (rest.length + 1)
        (encodeUnaryNat clause.length ++ satBinClauseHeaderStream rest)
        (clause.flatMap encodeCNFLiteral ++ satBinLiteralStream rest) =
        some {
          clauses := clause :: rest
          headerSuffix := []
          literalSuffix := []
        }
      have hheader :
          decodeUnaryNat (encodeUnaryNat clause.length ++
            satBinClauseHeaderStream rest) =
            some (clause.length, satBinClauseHeaderStream rest) :=
        decodeUnaryNat_encodeUnaryNat_append clause.length
          (satBinClauseHeaderStream rest)
      have hliterals :
          decodeCNFLiterals clause.length
            (clause.flatMap encodeCNFLiteral ++ satBinLiteralStream rest) =
            some (clause, satBinLiteralStream rest) :=
        decodeCNFLiterals_encode_append clause (satBinLiteralStream rest)
      simp only [decodeSATBinRetainedClauses, hheader, hliterals]
      simpa using ih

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
  simp [satBinClauseHeaderStream, satBinLiteralStream,
    encodeUnaryNat, encodeCNFLiteral]

end IMIA.Complexity
