import Mathlib
import Mathlib.Computability.TuringMachine.Computable
import IMIA.Complexity.FinTM2Execution
import IMIA.Complexity.SATBinTM2Skeleton
import IMIA.Complexity.SATBinTM2AssignmentLength

/-!
# W27.86 — Gate B3b.14: TM2 assignment-length comparison submachine

The machine compares the physical assignment and unary variable-count stacks
by consuming one symbol from each per iteration. Assignment symbols are
temporarily retained on the scratch stack. A missing counter symbol while an
assignment symbol remains rejects; after the assignment is exhausted, any
remaining counter symbol also rejects.

The machine checks lengths only. It does not inspect literal values, evaluate
clauses, or establish whole-verifier correctness or a polynomial transition
bound. The caller must supply the variable-count stack as a unary sequence of
true bits and the assignment as one Boolean per variable.
-/

namespace IMIA.Complexity

/-- Finite control labels for the lockstep assignment/counter scan. -/
inductive SATBinAssignmentLengthLabel
  | scanAssignment
  | scanCounter
  | checkCounterRemainder
  | accept
  | reject
  deriving DecidableEq, Fintype, Repr

/-- Destructive lockstep length comparison over the assignment and unary
variable-count stacks. The scratch stack retains the consumed assignment
symbols; this makes the comparison's data movement explicit. -/
def satBinAssignmentLengthTM2 : Turing.FinTM2 where
  K := SATBinStack
  k₀ := SATBinStack.assignment
  k₁ := SATBinStack.output
  Γ _ := Bool
  Λ := SATBinAssignmentLengthLabel
  main := SATBinAssignmentLengthLabel.scanAssignment
  σ := Option Bool
  initialState := none
  m
    | SATBinAssignmentLengthLabel.scanAssignment =>
        Turing.TM2.Stmt.pop SATBinStack.assignment
          (fun _ symbol => symbol)
          (Turing.TM2.Stmt.branch
            (fun symbol => symbol.isSome)
            (Turing.TM2.Stmt.push SATBinStack.scratch
              (fun symbol => symbol.getD false)
              (Turing.TM2.Stmt.goto
                (fun _ => SATBinAssignmentLengthLabel.scanCounter)))
            (Turing.TM2.Stmt.goto
              (fun _ => SATBinAssignmentLengthLabel.checkCounterRemainder)))
    | SATBinAssignmentLengthLabel.scanCounter =>
        Turing.TM2.Stmt.pop SATBinStack.frameCounter
          (fun _ symbol => symbol)
          (Turing.TM2.Stmt.branch
            (fun symbol => symbol == some true)
            (Turing.TM2.Stmt.goto
              (fun _ => SATBinAssignmentLengthLabel.scanAssignment))
            (Turing.TM2.Stmt.goto
              (fun _ => SATBinAssignmentLengthLabel.reject)))
    | SATBinAssignmentLengthLabel.checkCounterRemainder =>
        Turing.TM2.Stmt.pop SATBinStack.frameCounter
          (fun _ symbol => symbol)
          (Turing.TM2.Stmt.branch
            (fun symbol => symbol.isSome)
            (Turing.TM2.Stmt.goto
              (fun _ => SATBinAssignmentLengthLabel.reject))
            (Turing.TM2.Stmt.goto
              (fun _ => SATBinAssignmentLengthLabel.accept)))
    | SATBinAssignmentLengthLabel.accept => Turing.TM2.Stmt.halt
    | SATBinAssignmentLengthLabel.reject => Turing.TM2.Stmt.halt

/-- The comparator has five finite control labels. -/
theorem satBinAssignmentLengthTM2_label_count :
    Fintype.card SATBinAssignmentLengthLabel = 5 := by
  decide

/-- The comparator uses the declared assignment stack as its input role. -/
theorem satBinAssignmentLengthTM2_input_stack :
    satBinAssignmentLengthTM2.k₀ = SATBinStack.assignment := rfl

/-- The comparator uses the unary frame counter as its length reference. -/
theorem satBinAssignmentLengthTM2_counter_stack :
    SATBinStack.frameCounter ≠ SATBinStack.assignment := by
  decide

/-- If an assignment symbol remains, the first transition consumes it,
retains its value on scratch, and enters the counter-scan state. -/
theorem satBinAssignmentLengthTM2_assignment_present_advance
    (bit : Bool) (rest : List Bool)
    (stackState : SATBinStack → List Bool)
    (hassignment : stackState SATBinStack.assignment = bit :: rest) :
    finTM2Advance satBinAssignmentLengthTM2
      ({ l := some SATBinAssignmentLengthLabel.scanAssignment
         var := none
         stk := stackState } : satBinAssignmentLengthTM2.Cfg) =
      { l := some SATBinAssignmentLengthLabel.scanCounter
        var := some bit
        stk := Function.update
          (Function.update stackState SATBinStack.assignment rest)
          SATBinStack.scratch (bit :: stackState SATBinStack.scratch) } := by
  simp [finTM2Advance, Turing.FinTM2.step, Turing.TM2.step,
    satBinAssignmentLengthTM2, Turing.TM2.stepAux,
    hassignment, Function.update]
  rfl

/-- If the assignment is exhausted, the machine enters the counter-remainder
check instead of accepting immediately. -/
theorem satBinAssignmentLengthTM2_assignment_empty_advance
    (stackState : SATBinStack → List Bool)
    (hassignment : stackState SATBinStack.assignment = []) :
    finTM2Advance satBinAssignmentLengthTM2
      ({ l := some SATBinAssignmentLengthLabel.scanAssignment
         var := none
         stk := stackState } : satBinAssignmentLengthTM2.Cfg) =
      { l := some SATBinAssignmentLengthLabel.checkCounterRemainder
        var := none
        stk := Function.update stackState SATBinStack.assignment [] } := by
  simp [finTM2Advance, Turing.FinTM2.step, Turing.TM2.step,
    satBinAssignmentLengthTM2, Turing.TM2.stepAux,
    hassignment, Function.update]
  rfl

/-- A true unary counter symbol is consumed and the comparator returns to
the assignment scan. -/
theorem satBinAssignmentLengthTM2_counter_present_advance
    (rest : List Bool) (stackState : SATBinStack → List Bool)
    (hcounter : stackState SATBinStack.frameCounter = true :: rest) :
    finTM2Advance satBinAssignmentLengthTM2
      ({ l := some SATBinAssignmentLengthLabel.scanCounter
         var := some true
         stk := stackState } : satBinAssignmentLengthTM2.Cfg) =
      { l := some SATBinAssignmentLengthLabel.scanAssignment
        var := some true
        stk := Function.update stackState SATBinStack.frameCounter rest } := by
  simp [finTM2Advance, Turing.FinTM2.step, Turing.TM2.step,
    satBinAssignmentLengthTM2, Turing.TM2.stepAux,
    hcounter, Function.update]
  rfl

/-- An exhausted counter while an assignment symbol remains rejects. -/
theorem satBinAssignmentLengthTM2_counter_empty_rejects
    (stackState : SATBinStack → List Bool)
    (hcounter : stackState SATBinStack.frameCounter = []) :
    finTM2Advance satBinAssignmentLengthTM2
      ({ l := some SATBinAssignmentLengthLabel.scanCounter
         var := some false
         stk := stackState } : satBinAssignmentLengthTM2.Cfg) =
      { l := some SATBinAssignmentLengthLabel.reject
        var := none
        stk := Function.update stackState SATBinStack.frameCounter [] } := by
  simp [finTM2Advance, Turing.FinTM2.step, Turing.TM2.step,
    satBinAssignmentLengthTM2, Turing.TM2.stepAux,
    hcounter, Function.update]
  rfl

/-- With the assignment exhausted, a remaining unary counter symbol rejects. -/
theorem satBinAssignmentLengthTM2_extra_counter_rejects
    (bit : Bool) (rest : List Bool)
    (stackState : SATBinStack → List Bool)
    (hcounter : stackState SATBinStack.frameCounter = bit :: rest) :
    finTM2Advance satBinAssignmentLengthTM2
      ({ l := some SATBinAssignmentLengthLabel.checkCounterRemainder
         var := none
         stk := stackState } : satBinAssignmentLengthTM2.Cfg) =
      { l := some SATBinAssignmentLengthLabel.reject
        var := some bit
        stk := Function.update stackState SATBinStack.frameCounter rest } := by
  simp [finTM2Advance, Turing.FinTM2.step, Turing.TM2.step,
    satBinAssignmentLengthTM2, Turing.TM2.stepAux,
    hcounter, Function.update]
  rfl

/-- If both stacks are exhausted, the comparator enters its accept label. -/
theorem satBinAssignmentLengthTM2_both_empty_accepts
    (stackState : SATBinStack → List Bool)
    (hcounter : stackState SATBinStack.frameCounter = []) :
    finTM2Advance satBinAssignmentLengthTM2
      ({ l := some SATBinAssignmentLengthLabel.checkCounterRemainder
         var := none
         stk := stackState } : satBinAssignmentLengthTM2.Cfg) =
      { l := some SATBinAssignmentLengthLabel.accept
        var := none
        stk := Function.update stackState SATBinStack.frameCounter [] } := by
  simp [finTM2Advance, Turing.FinTM2.step, Turing.TM2.step,
    satBinAssignmentLengthTM2, Turing.TM2.stepAux,
    hcounter, Function.update]
  rfl

end IMIA.Complexity
