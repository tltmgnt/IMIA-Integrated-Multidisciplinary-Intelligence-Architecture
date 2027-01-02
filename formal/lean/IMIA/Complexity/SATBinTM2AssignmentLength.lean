import Mathlib
import IMIA.Complexity.SATBinTM2ClauseReconstruction

/-!
# W27.85 — Gate B3b.13: exact assignment-length contract for retained SAT_bin data

This layer composes the retained-stream CNF reconstruction with the
assignment-length condition from the canonical SAT certificate verifier.
It rejects malformed retained streams and assignments whose length differs
from the declared variable count.

This is a semantic contract over reconstructed data. It is not yet a TM2
subroutine, does not establish stack-to-assignment correspondence, and does
not evaluate clauses or prove a polynomial transition bound.
-/

namespace IMIA.Complexity

/-- Accept the assignment-length stage only when the retained streams
reconstruct a complete in-range CNF and the assignment has exactly one bit
per declared variable. Clause satisfaction is intentionally not checked. -/
def satBinRetainedAssignmentLengthValid
    (variableCount clauseCount : Nat)
    (headers literals assignment : List Bool) : Bool :=
  match decodeSATBinRetainedCNF variableCount clauseCount headers literals with
  | none => false
  | some _ => decide (assignment.length = variableCount)

/-- Exact characterization of the retained assignment-length contract. -/
theorem satBinRetainedAssignmentLengthValid_iff
    (variableCount clauseCount : Nat)
    (headers literals assignment : List Bool) :
    satBinRetainedAssignmentLengthValid
        variableCount clauseCount headers literals assignment = true ↔
      (∃ clauses,
        decodeSATBinRetainedCNF variableCount clauseCount headers literals =
          some clauses) ∧
        assignment.length = variableCount := by
  unfold satBinRetainedAssignmentLengthValid
  cases hdecode :
      decodeSATBinRetainedCNF variableCount clauseCount headers literals with
  | none =>
      simp [hdecode]
  | some clauses =>
      simp [hdecode]

/-- A short assignment is rejected even when the retained CNF is valid. -/
theorem satBinRetainedAssignmentLengthValid_rejects_short
    (variableCount clauseCount : Nat)
    (headers literals assignment : List Bool)
    (hvalid : decodeSATBinRetainedCNF
      variableCount clauseCount headers literals ≠ none)
    (hshort : assignment.length < variableCount) :
    satBinRetainedAssignmentLengthValid
      variableCount clauseCount headers literals assignment = false := by
  unfold satBinRetainedAssignmentLengthValid
  cases hdecode :
      decodeSATBinRetainedCNF variableCount clauseCount headers literals with
  | none => exact False.elim (hvalid hdecode)
  | some clauses =>
      simp [hdecode, Nat.ne_of_lt hshort]

/-- A long assignment is rejected even when the retained CNF is valid. -/
theorem satBinRetainedAssignmentLengthValid_rejects_long
    (variableCount clauseCount : Nat)
    (headers literals assignment : List Bool)
    (hvalid : decodeSATBinRetainedCNF
      variableCount clauseCount headers literals ≠ none)
    (hlong : variableCount < assignment.length) :
    satBinRetainedAssignmentLengthValid
      variableCount clauseCount headers literals assignment = false := by
  unfold satBinRetainedAssignmentLengthValid
  cases hdecode :
      decodeSATBinRetainedCNF variableCount clauseCount headers literals with
  | none => exact False.elim (hvalid hdecode)
  | some clauses =>
      simp [hdecode, Nat.ne_of_gt hlong]

/-- A valid retained empty formula accepts exactly an empty assignment. -/
theorem satBinRetainedAssignmentLengthValid_empty :
    satBinRetainedAssignmentLengthValid 0 0 [] [] [] = true := by
  rfl

/-- A valid one-variable empty-clause-set instance rejects an empty
assignment because its certificate is too short. -/
theorem satBinRetainedAssignmentLengthValid_rejects_empty_for_one_variable :
    satBinRetainedAssignmentLengthValid 1 0 [] [] [] = false := by
  rfl

/-- A valid one-variable empty-clause-set instance accepts a one-bit
assignment at the length-check stage. This is not a clause-satisfaction
claim. -/
theorem satBinRetainedAssignmentLengthValid_one_variable :
    satBinRetainedAssignmentLengthValid 1 0 [] [] [true] = true := by
  rfl

/-- Malformed retained streams are rejected regardless of assignment size. -/
theorem satBinRetainedAssignmentLengthValid_rejects_malformed :
    satBinRetainedAssignmentLengthValid 1 1 [true] [] [false] = false := by
  rfl

end IMIA.Complexity
