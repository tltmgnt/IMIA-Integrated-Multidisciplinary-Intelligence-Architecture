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
    hcounter]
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
  rw [satBinAssignmentLengthTM2_assignment_present_advance
    bit assignmentRest stackState hassignment]
  exact satBinAssignmentLengthTM2_counter_present_advance_general
    (some bit) counterRest
    (Function.update
      (Function.update stackState SATBinStack.assignment assignmentRest)
      SATBinStack.scratch (bit :: stackState SATBinStack.scratch))
    hcounter'


/-- The assignment transition overwrites the auxiliary register with the
popped assignment bit, independently of its previous value. -/
theorem satBinAssignmentLengthTM2_assignment_present_advance_general
    (prior : Option Bool) (bit : Bool) (rest : List Bool)
    (stackState : SATBinStack → List Bool)
    (hassignment : stackState SATBinStack.assignment = bit :: rest) :
    finTM2Advance satBinAssignmentLengthTM2
      ({ l := some SATBinAssignmentLengthLabel.scanAssignment
         var := prior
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

/-- One complete lockstep iteration works for every prior auxiliary-register
value: it consumes one assignment bit and one true unary counter bit. -/
theorem satBinAssignmentLengthTM2_lockstep_pair_general
    (prior : Option Bool) (bit : Bool)
    (assignmentRest counterRest : List Bool)
    (stackState : SATBinStack → List Bool)
    (hassignment :
      stackState SATBinStack.assignment = bit :: assignmentRest)
    (hcounter :
      stackState SATBinStack.frameCounter = true :: counterRest) :
    finTM2RunN satBinAssignmentLengthTM2 2
      ({ l := some SATBinAssignmentLengthLabel.scanAssignment
         var := prior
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
           var := prior
           stk := stackState } : satBinAssignmentLengthTM2.Cfg)) = _
  rw [satBinAssignmentLengthTM2_assignment_present_advance_general
    prior bit assignmentRest stackState hassignment]
  exact satBinAssignmentLengthTM2_counter_present_advance_general
    (some bit) counterRest
    (Function.update
      (Function.update stackState SATBinStack.assignment assignmentRest)
      SATBinStack.scratch (bit :: stackState SATBinStack.scratch))
    hcounter'

/-- After exactly one pair per bit, the assignment and unary counter stacks
are both empty, and scratch contains the original assignment in reverse
(LIFO) order. The initial auxiliary register is unrestricted. -/
theorem satBinAssignmentLengthTM2_arbitrary_run
    (bits : List Bool) (prior : Option Bool)
    (stackState : SATBinStack → List Bool)
    (hassignment : stackState SATBinStack.assignment = bits)
    (hcounter :
      stackState SATBinStack.frameCounter = List.replicate bits.length true) :
    let final := finTM2RunN satBinAssignmentLengthTM2 (2 * bits.length)
      ({ l := some SATBinAssignmentLengthLabel.scanAssignment
         var := prior
         stk := stackState } : satBinAssignmentLengthTM2.Cfg)
    final.l = some SATBinAssignmentLengthLabel.scanAssignment ∧
    final.stk SATBinStack.assignment = [] ∧
    final.stk SATBinStack.frameCounter = [] ∧
    final.stk SATBinStack.scratch = bits.reverse ++ stackState SATBinStack.scratch := by
  induction bits generalizing prior stackState with
  | nil =>
      dsimp only
      simp [finTM2RunN, hassignment, hcounter]
      exact ⟨rfl, rfl, rfl, rfl⟩
  | cons bit rest ih =>
      have hcounterHead :
          stackState SATBinStack.frameCounter = true :: List.replicate rest.length true := by
        simp [hcounter, List.replicate_succ]
      have hpair := satBinAssignmentLengthTM2_lockstep_pair_general
        prior bit rest (List.replicate rest.length true) stackState
        hassignment hcounterHead
      let afterPair :=
        Function.update
          (Function.update
            (Function.update stackState SATBinStack.assignment rest)
            SATBinStack.scratch (bit :: stackState SATBinStack.scratch))
          SATBinStack.frameCounter (List.replicate rest.length true)
      have hassignAfter : afterPair SATBinStack.assignment = rest := by
        simp [afterPair, Function.update]
      have hcounterAfter :
          afterPair SATBinStack.frameCounter = List.replicate rest.length true := by
        simp [afterPair, Function.update]
      have hrun :
          finTM2RunN satBinAssignmentLengthTM2 (2 * (rest.length + 1))
            ({ l := some SATBinAssignmentLengthLabel.scanAssignment
               var := prior
               stk := stackState } : satBinAssignmentLengthTM2.Cfg) =
          finTM2RunN satBinAssignmentLengthTM2 (2 * rest.length)
            (finTM2RunN satBinAssignmentLengthTM2 2
              ({ l := some SATBinAssignmentLengthLabel.scanAssignment
                 var := prior
                 stk := stackState } : satBinAssignmentLengthTM2.Cfg)) := by
        rw [show 2 * (rest.length + 1) = 2 + 2 * rest.length by omega]
        exact finTM2RunN_add satBinAssignmentLengthTM2 2 (2 * rest.length)
          ({ l := some SATBinAssignmentLengthLabel.scanAssignment
             var := prior
             stk := stackState } : satBinAssignmentLengthTM2.Cfg)
      dsimp only
      simp only [List.length_cons]
      rw [hrun, hpair]
      have htail := ih (some true) afterPair hassignAfter hcounterAfter
      simp only at htail
      refine ⟨?_, ?_, ?_, ?_⟩
      · exact htail.1
      · exact htail.2.1
      · exact htail.2.2.1
      · have hscratchAfter : afterPair SATBinStack.scratch =
            bit :: stackState SATBinStack.scratch := by
          simp [afterPair]
        have htailScratch := htail.2.2.2
        rw [hscratchAfter] at htailScratch
        calc
          (finTM2RunN satBinAssignmentLengthTM2 (2 * rest.length)
            (finTM2RunN satBinAssignmentLengthTM2 2
              ({ l := some SATBinAssignmentLengthLabel.scanAssignment
                 var := prior
                 stk := stackState } : satBinAssignmentLengthTM2.Cfg))).stk
              SATBinStack.scratch =
              rest.reverse ++ (bit :: stackState SATBinStack.scratch) := htailScratch
          _ = (bit :: rest).reverse ++ stackState SATBinStack.scratch := by
            simp [List.reverse_cons, List.append_assoc]

end IMIA.Complexity
