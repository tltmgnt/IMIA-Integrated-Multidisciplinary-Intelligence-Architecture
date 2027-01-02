import Mathlib
import Mathlib.Computability.TuringMachine.Computable

/-!
# W27.69 — SAT_bin finite-TM2 structural skeleton

This module fixes the finite stack roles and finite control-state vocabulary
for the SAT_bin verifier machine described in W27.67.

IMPORTANT: the current program body halts immediately. This is deliberately
only the B3b.1 finite-structure scaffold. It does not parse inputs, compute
satBinVerifier, or provide a TM2ComputableInPolyTime witness. Later gates
replace the halt-only program with verified subroutines and prove their
semantics and cost.
-/

namespace IMIA.Complexity

/-- The twelve logical stack roles required by the SAT_bin construction. -/
inductive SATBinStack
  | input
  | instanceBits
  | assignment
  | assignmentScan
  | frameCounter
  | clauseCounter
  | literalCounter
  | indexCounter
  | scratch
  | literalData
  | clauseData
  | output
  deriving DecidableEq, Fintype, Repr

/-- Finite control phases. Unbounded counters and parsed data stay on stacks. -/
inductive SATBinPhase
  | framePrefix
  | extractInstance
  | parseVariableCount
  | parseClauseCount
  | parseClause
  | parseLiteral
  | checkVariableRange
  | checkAssignmentLength
  | evaluateLiteral
  | finishClause
  | finishFormula
  | reject
  | accept
  deriving DecidableEq, Fintype, Repr

/-- Finite-stack machine shape for the SAT_bin verifier.

All stack alphabets are Boolean. The input and output stacks are distinct;
the remaining stacks provide unbounded list storage while the index type and
control state remain finite. The current program intentionally halts at its
entry point and is not yet a verifier. -/
def satBinTM2Skeleton : Turing.FinTM2 where
  K := SATBinStack
  k₀ := SATBinStack.input
  k₁ := SATBinStack.output
  Γ _ := Bool
  Λ := Unit
  main := ()
  σ := SATBinPhase
  initialState := SATBinPhase.framePrefix
  m _ := Turing.TM2.Stmt.halt

/-- The machine has exactly twelve finite stack roles. -/
theorem satBinTM2Skeleton_stack_count :
    Fintype.card SATBinStack = 12 := by
  decide

/-- The control-state vocabulary is finite. -/
theorem satBinTM2Skeleton_phase_count :
    Fintype.card SATBinPhase = 13 := by
  decide

/-- The input stack alphabet is definitionally Boolean. -/
theorem satBinTM2Skeleton_input_alphabet_eq_bool :
    satBinTM2Skeleton.Γ satBinTM2Skeleton.k₀ = Bool := rfl

/-- The output stack alphabet is definitionally Boolean. -/
theorem satBinTM2Skeleton_output_alphabet_eq_bool :
    satBinTM2Skeleton.Γ satBinTM2Skeleton.k₁ = Bool := rfl

/-- Boolean stack symbols form a finite alphabet. -/
example : Fintype Bool := inferInstance

end IMIA.Complexity
