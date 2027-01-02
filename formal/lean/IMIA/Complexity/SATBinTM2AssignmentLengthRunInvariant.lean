import Mathlib
import Mathlib.Computability.TuringMachine.Computable
import IMIA.Complexity.FinTM2Execution
import IMIA.Complexity.SATBinTM2AssignmentLengthMachine

/-!
# W27.87 — Gate B3b.15: assignment-length lockstep execution invariant

This module lifts the local comparator transitions into a concrete two-step
execution theorem. One pair consumes one assignment bit and one unary counter
bit, preserves the assignment bit on scratch, and returns to the assignment
scan state.

This is a one-pair execution invariant only. It does not yet establish an
arbitrary-length run theorem, the final accept/reject iff contract, clause
evaluation, or a polynomial transition bound.
-/

namespace IMIA.Complexity

/-- The counter transition overwrites the auxiliary register with the popped
counter symbol, so its correctness is independent of the register's prior
value. -/
theorem satBinAssignmentLengthTM2_counter_present_advance_general
    (prior : Option Bool) (rest : List Bool)
    (stackState : SATBinStack → List Bool)
    (hcounter : stackState SATBinStack.frameCounter = true :: rest) :
    finTM2Advance satBinAssignmentLengthTM2
      ({ l := some SATBinAssignmentLengthLabel.scanCounter
         var := prior
         stk := stackState } : satBinAssignmentLengthTM2.Cfg) =
      { l := some SATBinAssignmentLengthLabel.scanAssignment
        var := some true
        stk := Function.update stackState SATBinStack.frameCounter rest } := by
  simp [finTM2Advance, Turing.FinTM2.step, Turing.TM2.step,
    satBinAssignmentLengthTM2, Turing.TM2.stepAux,
    hcounter, Function.update]
  rfl

/-- One complete lockstep iteration consumes one assignment bit and one true
unary counter bit. The assignment bit is pushed onto scratch in LIFO order. -/
theorem satBinAssignmentLengthTM2_lockstep_pair
    (bit : Bool) (assignmentRest counterRest : List Bool)
    (stackState : SATBinStack → List Bool)
    (hassignment :
      stackState SATBinStack.assignment = bit :: assignmentRest)
    (hcounter :
      stackState SATBinStack.frameCounter = true :: counterRest) :
    finTM2RunN satBinAssignmentLengthTM2 2
      ({ l := some SATBinAssignmentLengthLabel.scanAssignment
         var := none
         stk := stackState } : satBinAssignmentLengthTM2.Cfg) =
      { l := some SATBinAssignmentLengthLabel.scanAssignment
        var := some true
        stk := Function.update
          (Function.update
            (Function.update stackState SATBinStack.assignment assignmentRest)
            SATBinStack.scratch (bit :: stackState SATBinStack.scratch))
          SATBinStack.frameCounter counterRest } := by
  have hcounter' :
      (Function.update
        (Function.update stackState SATBinStack.assignment assignmentRest)
        SATBinStack.scratch (bit :: stackState SATBinStack.scratch))
        SATBinStack.frameCounter = true :: counterRest := by
    simp [Function.update, hcounter]
  change finTM2Advance satBinAssignmentLengthTM2
      (finTM2Advance satBinAssignmentLengthTM2
        ({ l := some SATBinAssignmentLengthLabel.scanAssignment
           var := none
           stk := stackState } : satBinAssignmentLengthTM2.Cfg)) = _
  calc
    finTM2Advance satBinAssignmentLengthTM2
        (finTM2Advance satBinAssignmentLengthTM2
          ({ l := some SATBinAssignmentLengthLabel.scanAssignment
             var := none
             stk := stackState } : satBinAssignmentLengthTM2.Cfg)) =
        finTM2Advance satBinAssignmentLengthTM2
          ({ l := some SATBinAssignmentLengthLabel.scanCounter
             var := some bit
             stk := Function.update
               (Function.update stackState SATBinStack.assignment assignmentRest)
               SATBinStack.scratch (bit :: stackState SATBinStack.scratch) } :
             satBinAssignmentLengthTM2.Cfg) := by
          rw [satBinAssignmentLengthTM2_assignment_present_advance
            bit assignmentRest stackState hassignment]
    _ = { l := some SATBinAssignmentLengthLabel.scanAssignment
          var := some true
          stk := Function.update
            (Function.update
              (Function.update stackState SATBinStack.assignment assignmentRest)
              SATBinStack.scratch (bit :: stackState SATBinStack.scratch))
            SATBinStack.frameCounter counterRest } := by
          exact satBinAssignmentLengthTM2_counter_present_advance_general
            (some bit) counterRest
            (Function.update
              (Function.update stackState SATBinStack.assignment assignmentRest)
              SATBinStack.scratch (bit :: stackState SATBinStack.scratch))
            hcounter'

end IMIA.Complexity
